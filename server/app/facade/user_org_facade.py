"""
用户/组织用例编排层
author: lidd
version: 2026-02-10
"""

import hashlib
import time
import uuid
import ulid
import jwt
from typing import Optional

import config

from app.domain.user_org import policies
from app.domain.user_org.policies import (
    ROLE_ORG_ADMIN,
    VERIFICATION_CODE_EXPIRE,
)
from app.infra.db.repository.user import UserRepository
from app.infra.db.repository.org import OrgRepository, UserRoleRepository
from app.infra.cache.redis_connector import redis_connection_method
from app.schema.user_org import *


class UserOrgFacade:
    """用户/组织用例编排"""

    def __init__(self):
        self._user_repo = UserRepository()
        self._org_repo = OrgRepository()
        self._role_repo = UserRoleRepository()


    def register_user(self, req: RegisterUserRequest) -> UserInfo:
        """
        注册用户

        规则：
        - 邮箱格式校验
        - 密码强度校验
        - 邮箱唯一性校验
        - 组织存在性和状态校验
        """
        # 规则校验
        policies.validate_email_format(req.user_email)
        policies.validate_password_strength(req.password)

        # 邮箱唯一性
        email_exists = self._user_repo.exists(user_email=req.user_email)
        policies.check_email_unique(email_exists)

        # 组织存在性和状态
        org_exists = self._org_repo.exists(req.org_id)
        org_status = self._org_repo.get_status(req.org_id)
        policies.check_org_exists_and_enabled(org_exists, org_status)

        # 创建用户
        user_id = self._generate_user_id()
        hashed_password = self._hash_password(req.password)

        self._user_repo.create(
            user_id=user_id,
            user_name=req.user_name,
            org_id=req.org_id,
            password=hashed_password,
            user_email=req.user_email,
            status="enable",
        )

        # 分配默认角色（普通用户）
        self._role_repo.create(
            user_id=user_id,
            org_id=req.org_id,
            role_identity="user",
            role_name="普通用户",
        )

        return UserInfo(
            user_id=user_id,
            user_name=req.user_name,
            user_email=req.user_email,
            org_id=req.org_id,
            status="enable",
            roles=["user"],
        )


    def login(self, req: LoginRequest) -> LoginResponse:
        """
        用户登录

        规则：
        - 用户存在校验
        - 用户状态校验
        - 组织状态校验（超管不校验）
        - 密码校验
        - 登录失败次数校验
        """
        # 查询用户
        user = self._user_repo.query(user_email=req.user_email)
        if isinstance(user, list):
            user = user[0] if user else None

        policies.check_user_exists(user is not None)

        # 登录失败次数检查
        fail_count, is_locked = self._get_login_fail_status(req.user_email)
        policies.check_login_attempts(fail_count, is_locked)

        # 用户状态
        policies.check_user_enabled(user.status)

        # 获取用户角色
        roles = self._role_repo.get_user_roles(user.user_id)

        if policies.ROLE_ADMIN not in roles:
            # 非超管进行组织状态校验
            org_status = self._org_repo.get_status(user.org_id)
            policies.check_org_enabled_for_login(org_status)

        # 密码校验
        password_match = self._verify_password(req.password, user.password)
        if not password_match:
            self._record_login_fail(req.user_email)
            policies.check_password_correct(False)

        # 登录成功，清除失败记录
        self._clear_login_fail(req.user_email)

        # 生成 JWT token
        token = self._generate_jwt_token(user.user_id, user.user_name)

        return LoginResponse(
            token=token
        )


    def change_password(self, req: ChangePasswordRequest) -> bool:
        """
        修改密码

        规则：
        - 原密码校验
        - 新密码强度校验
        - 新旧密码不同
        """
        # 查询用户
        user = self._user_repo.query(user_id=req.user_id)
        policies.check_user_exists(user is not None)

        # 原密码校验
        password_match = self._verify_password(req.old_password, user.password)
        policies.check_old_password_correct(password_match)

        # 新密码强度
        policies.validate_password_strength(req.new_password)

        # 新旧密码不同
        policies.check_new_password_different(req.old_password, req.new_password)

        # 更新密码
        hashed_password = self._hash_password(req.new_password)
        return self._user_repo.update_password(req.user_id, hashed_password)

    def send_verification_code(self, user_email: str) -> str:
        """
        发送验证码

        规则：
        - 邮箱格式校验
        - 用户存在校验
        - 30分钟内只能发送1次
        """
        policies.validate_email_format(user_email)

        # 用户存在
        user_exists = self._user_repo.exists(user_email=user_email)
        policies.check_user_exists(user_exists)

        # 发送频率限制
        current_ts = int(time.time())
        last_send_ts = self._get_last_verification_code_send_time(user_email)
        policies.check_verification_code_send_limit(last_send_ts, current_ts)

        # 生成验证码
        code = self._generate_verification_code()

        # 存储验证码
        self._save_verification_code(user_email, code, current_ts)

        # TODO: 实际发送邮件
        return code

    def reset_password(self, req: ResetPasswordRequest) -> bool:
        """
        重置密码

        规则：
        - 验证码有效性校验
        - 新密码强度校验
        """
        # 验证码校验
        is_valid, is_expired = self._verify_verification_code(
            req.user_email, req.verification_code
        )
        policies.check_verification_code_valid(is_valid, is_expired)

        # 新密码强度
        policies.validate_password_strength(req.new_password)

        # 查询用户
        users = self._user_repo.query(user_email=req.user_email)
        user = users[0] if users else None
        policies.check_user_exists(user is not None)

        # 更新密码
        hashed_password = self._hash_password(req.new_password)
        result = self._user_repo.update_password(user.user_id, hashed_password)

        # 清除验证码
        self._clear_verification_code(req.user_email)

        return result


    def delete_user(self, req: DeleteUserRequest) -> bool:
        """
        删除用户

        规则：
        - 不能删除自己
        - 只有组织管理员可以删除组织内的用户
        - 删除用户时需处理关联数据
        """
        # 不能删除自己
        policies.check_cannot_delete_self(req.operator_id, req.target_user_id)

        # 查询操作者和目标用户
        operator = self._user_repo.query(user_id=req.operator_id)
        target_user = self._user_repo.query(user_id=req.target_user_id)

        policies.check_user_exists(operator is not None)
        policies.check_user_exists(target_user is not None)

        # 权限校验
        operator_roles = self._role_repo.get_user_roles(req.operator_id)
        policies.check_delete_permission(
            operator_roles, target_user.org_id, operator.org_id
        )

        # 删除关联数据
        self._role_repo.delete_by_user(req.target_user_id)
        # TODO: 删除 API Key、服务等关联数据

        # 软删除用户
        return self._user_repo.soft_delete(req.target_user_id, req.operator_id)


    def assign_role(self, req: AssignRoleRequest) -> bool:
        """
        分配角色

        规则：
        - 只有组织管理员可以分配角色
        - 只能操作同组织的用户
        """
        # 查询操作者和目标用户
        operator = self._user_repo.query(user_id=req.operator_id)
        target_user = self._user_repo.query(user_id=req.target_user_id)

        policies.check_user_exists(operator is not None)
        policies.check_user_exists(target_user is not None)

        # 权限校验
        operator_roles = self._role_repo.get_user_roles(req.operator_id)
        policies.check_assign_role_permission(operator_roles)

        # 同组织校验
        policies.check_same_org_operation(
            operator_roles, operator.org_id, target_user.org_id
        )

        # 分配角色
        self._role_repo.create(
            user_id=req.target_user_id,
            org_id=target_user.org_id,
            role_identity=req.role_identity,
            role_name=req.role_name,
        )
        return True

    def remove_role(self, operator_id: str, target_user_id: str, role_identity: str) -> bool:
        """
        移除角色

        规则：
        - 只有组织管理员可以操作
        - 只能操作同组织的用户
        - 组织至少保留一个管理员
        """
        # 查询操作者和目标用户
        operator = self._user_repo.query(user_id=operator_id)
        target_user = self._user_repo.query(user_id=target_user_id)

        policies.check_user_exists(operator is not None)
        policies.check_user_exists(target_user is not None)

        # 权限校验
        operator_roles = self._role_repo.get_user_roles(operator_id)
        policies.check_assign_role_permission(operator_roles)

        # 同组织校验
        policies.check_same_org_operation(
            operator_roles, operator.org_id, target_user.org_id
        )

        # 如果移除的是管理员角色，检查组织是否还有其他管理员
        if role_identity == ROLE_ORG_ADMIN:
            admin_count = self._role_repo.count_org_admins(target_user.org_id)
            policies.check_org_has_admin(admin_count, is_removing_admin=True)

        return self._role_repo.delete(target_user_id, role_identity)


    @staticmethod
    def _generate_user_id() -> str:
        return str(uuid.uuid4()).replace("-", "")

    @staticmethod
    def _generate_ulid() -> str:
        return str(ulid.new()).lower()

    def _generate_jwt_token(self, user_id: str, user_name: str) -> str:
        """
        生成 JWT token

        payload 包含：user_id, user_name, timestamp, jwt_id
        使用 HS256 算法，密钥为 config.JET_SECRET
        """
        jwt_id = self._generate_ulid()
        timestamp = int(time.time())

        payload = {
            "user_id": user_id,
            "user_name": user_name,
            "timestamp": timestamp,
            "jwt_id": jwt_id,
        }

        token = jwt.encode(payload, config.JET_SECRET, algorithm="HS256")
        return token

    @staticmethod
    def _hash_password(password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()


    @staticmethod
    def _verify_password(plain_password: str, hashed_password: str) -> bool:
        return hashlib.md5(plain_password.encode("utf-8")).hexdigest() == hashed_password

    @staticmethod
    def _generate_verification_code() -> str:
        import random
        return "".join(random.choices("0123456789", k=6))


    def _get_login_fail_status(self, user_email: str) -> tuple[int, bool]:
        """获取登录失败状态"""
        redis_conn = redis_connection_method()
        if not redis_conn:
            return 0, False

        key = f"login_fail:{user_email}"
        fail_count = redis_conn.get(key)
        if fail_count is None:
            return 0, False

        fail_count = int(fail_count)
        is_locked = fail_count >= policies.LOGIN_FAIL_MAX_ATTEMPTS
        return fail_count, is_locked

    def _record_login_fail(self, user_email: str):
        """记录登录失败"""
        redis_conn = redis_connection_method()
        if not redis_conn:
            return

        key = f"login_fail:{user_email}"
        redis_conn.incr(key)
        redis_conn.expire(key, policies.LOGIN_FAIL_LOCK_DURATION)

    def _clear_login_fail(self, user_email: str):
        """清除登录失败记录"""
        redis_conn = redis_connection_method()
        if not redis_conn:
            return
        redis_conn.delete(f"login_fail:{user_email}")

    def _get_last_verification_code_send_time(self, user_email: str) -> Optional[int]:
        """获取上次验证码发送时间"""
        redis_conn = redis_connection_method()
        if not redis_conn:
            return None

        key = f"verification_code_time:{user_email}"
        ts = redis_conn.get(key)
        return int(ts) if ts else None

    def _save_verification_code(self, user_email: str, code: str, send_time: int):
        """保存验证码"""
        redis_conn = redis_connection_method()
        if not redis_conn:
            return

        code_key = f"verification_code:{user_email}"
        time_key = f"verification_code_time:{user_email}"

        redis_conn.setex(code_key, VERIFICATION_CODE_EXPIRE, code)
        redis_conn.setex(time_key, policies.VERIFICATION_CODE_INTERVAL, str(send_time))

    def _verify_verification_code(self, user_email: str, code: str) -> tuple[bool, bool]:
        """验证验证码，返回 (是否有效, 是否过期)"""
        redis_conn = redis_connection_method()
        if not redis_conn:
            return False, True

        key = f"verification_code:{user_email}"
        stored_code = redis_conn.get(key)

        if stored_code is None:
            return False, True  # 不存在视为过期

        is_valid = stored_code.decode() == code
        return is_valid, False

    def _clear_verification_code(self, user_email: str):
        """清除验证码"""
        redis_conn = redis_connection_method()
        if not redis_conn:
            return
        redis_conn.delete(f"verification_code:{user_email}")
        redis_conn.delete(f"verification_code_time:{user_email}")
