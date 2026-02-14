"""
用户/组织业务规则校验
author: lidd
version: 2026-02-10

纯业务规则，不依赖数据库、框架、外部服务。
"""

import re
from dataclasses import dataclass
from typing import Optional


# ==================== 异常定义 ====================


class PolicyViolation(Exception):
    """业务规则违反异常"""

    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


# ==================== 常量 ====================


PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 32
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
PASSWORD_REGEX = re.compile(r"^(?=.*[a-zA-Z])(?=.*\d)(?=.*[!@#$%^&*(),.?\":{}|<>]).{8,32}$")

# 角色标识
ROLE_ADMIN = "admin"  # 超管
ROLE_ORG_ADMIN = "org_admin"  # 组织管理员
ROLE_SERVICE_PROVIDER = "service_provider"  # 服务提供者
ROLE_USER = "user"  # 普通用户

# 验证码发送间隔（秒）
VERIFICATION_CODE_INTERVAL = 30 * 60  # 30分钟
VERIFICATION_CODE_EXPIRE = 5 * 60  # 5分钟有效期

# 登录失败锁定
LOGIN_FAIL_MAX_ATTEMPTS = 5
LOGIN_FAIL_LOCK_DURATION = 30 * 60  # 30分钟


# ==================== 1. 注册用户规则 ====================


def validate_email_format(email: str) -> None:
    """校验邮箱格式"""
    if not email or not EMAIL_REGEX.match(email):
        raise PolicyViolation("INVALID_EMAIL_FORMAT", "邮箱格式不正确")


def validate_password_strength(password: str) -> None:
    """
    校验密码强度
    - 长度 8-32 位
    - 必须包含字母、数字、特殊字符
    """
    if not password:
        raise PolicyViolation("EMPTY_PASSWORD", "密码不能为空")
    if len(password) < PASSWORD_MIN_LENGTH:
        raise PolicyViolation("PASSWORD_TOO_SHORT", f"密码长度不能少于{PASSWORD_MIN_LENGTH}位")
    if len(password) > PASSWORD_MAX_LENGTH:
        raise PolicyViolation("PASSWORD_TOO_LONG", f"密码长度不能超过{PASSWORD_MAX_LENGTH}位")
    if not PASSWORD_REGEX.match(password):
        raise PolicyViolation("PASSWORD_WEAK", "密码必须包含字母、数字和特殊字符")


def check_email_unique(email_exists: bool) -> None:
    """校验邮箱唯一性（调用方传入查询结果）"""
    if email_exists:
        raise PolicyViolation("EMAIL_ALREADY_EXISTS", "该邮箱已被注册")


def check_org_exists_and_enabled(org_exists: bool, org_status: Optional[str]) -> None:
    """校验组织存在性和状态"""
    if not org_exists:
        raise PolicyViolation("ORG_NOT_FOUND", "组织不存在")
    if org_status != "enable":
        raise PolicyViolation("ORG_DISABLED", "组织已停用")


# ==================== 2. 登录规则 ====================


def check_user_exists(user_exists: bool) -> None:
    """校验用户是否存在"""
    if not user_exists:
        raise PolicyViolation("USER_NOT_FOUND", "用户不存在")


def check_user_enabled(user_status: str) -> None:
    """校验用户状态"""
    if user_status == "deleted":
        raise PolicyViolation("USER_DELETED", "用户已删除")
    if user_status == "disable":
        raise PolicyViolation("USER_DISABLED", "用户已被禁用")


def check_password_correct(password_match: bool) -> None:
    """校验密码是否正确"""
    if not password_match:
        raise PolicyViolation("PASSWORD_INCORRECT", "密码错误")


def check_login_attempts(fail_count: int, is_locked: bool) -> None:
    """校验登录失败次数"""
    if is_locked:
        raise PolicyViolation("ACCOUNT_LOCKED", f"账户已锁定，请{LOGIN_FAIL_LOCK_DURATION // 60}分钟后重试")
    if fail_count >= LOGIN_FAIL_MAX_ATTEMPTS:
        raise PolicyViolation("TOO_MANY_ATTEMPTS", "登录失败次数过多，账户已锁定")


def check_org_enabled_for_login(org_status: Optional[str]) -> None:
    """校验组织状态（组织停用时用户不可登录）"""
    if org_status != "enable":
        raise PolicyViolation("ORG_DISABLED", "所属组织已停用，无法登录")


# ==================== 3. 修改密码规则 ====================


def check_old_password_correct(password_match: bool) -> None:
    """校验原密码是否正确"""
    if not password_match:
        raise PolicyViolation("OLD_PASSWORD_INCORRECT", "原密码错误")


def check_new_password_different(old_password: str, new_password: str) -> None:
    """校验新旧密码不同"""
    if old_password == new_password:
        raise PolicyViolation("PASSWORD_SAME_AS_OLD", "新密码不能与原密码相同")


# ==================== 4. 重置密码规则 ====================


def check_verification_code_valid(is_valid: bool, is_expired: bool) -> None:
    """校验验证码有效性"""
    if not is_valid:
        raise PolicyViolation("INVALID_VERIFICATION_CODE", "验证码错误")
    if is_expired:
        raise PolicyViolation("VERIFICATION_CODE_EXPIRED", "验证码已过期")


def check_verification_code_send_limit(
    last_send_timestamp: Optional[int],
    current_timestamp: int,
) -> None:
    """校验验证码发送频率（30分钟内只能发送1次）"""
    if last_send_timestamp is not None:
        elapsed = current_timestamp - last_send_timestamp
        if elapsed < VERIFICATION_CODE_INTERVAL:
            remaining = (VERIFICATION_CODE_INTERVAL - elapsed) // 60
            raise PolicyViolation(
                "VERIFICATION_CODE_RATE_LIMITED",
                f"验证码发送过于频繁，请{remaining}分钟后重试",
            )


# ==================== 5. 删除用户规则 ====================


def check_cannot_delete_self(operator_id: str, target_user_id: str) -> None:
    """不能删除自己"""
    if operator_id == target_user_id:
        raise PolicyViolation("CANNOT_DELETE_SELF", "不能删除自己")


def check_delete_permission(operator_roles: list[str], target_org_id: str, operator_org_id: str) -> None:
    """
    校验删除权限
    - 只有组织管理员（org_admin）可以删除组织内的用户
    - 超管（admin）可以删除任意用户
    """
    if ROLE_ADMIN in operator_roles:
        return  # 超管可删除任意用户

    if ROLE_ORG_ADMIN not in operator_roles:
        raise PolicyViolation("NO_DELETE_PERMISSION", "只有组织管理员可以删除用户")

    if target_org_id != operator_org_id:
        raise PolicyViolation("CROSS_ORG_OPERATION", "不能删除其他组织的用户")


# ==================== 6. 角色/权限规则 ====================


def check_assign_role_permission(operator_roles: list[str]) -> None:
    """只有组织管理员可以分配角色"""
    if ROLE_ADMIN not in operator_roles and ROLE_ORG_ADMIN not in operator_roles:
        raise PolicyViolation("NO_ASSIGN_ROLE_PERMISSION", "只有组织管理员可以分配角色")


def check_org_has_admin(org_admin_count: int, is_removing_admin: bool) -> None:
    """组织至少保留一个管理员"""
    if is_removing_admin and org_admin_count <= 1:
        raise PolicyViolation("ORG_MUST_HAVE_ADMIN", "组织至少需要保留一个管理员")


# ==================== 7. 组织约束规则 ====================


def check_same_org_operation(
    operator_roles: list[str],
    operator_org_id: str,
    target_org_id: str,
) -> None:
    """用户只能操作同组织内数据（除超管外）"""
    if ROLE_ADMIN in operator_roles:
        return  # 超管可跨组织操作

    if operator_org_id != target_org_id:
        raise PolicyViolation("CROSS_ORG_OPERATION", "不能操作其他组织的数据")
