"""
author: WuZhengJin
date: 2025/12/09
用户管理模块 view
    提供用户相关的各种操作方法，包括：
    - 用户登录、注册、退出
    - 密码重置、修改密码
    - 用户信息管理
    - 组织管理
    - 角色管理
"""

import json
import os
import random
import re
import string
import time
import traceback
from datetime import datetime
from sqlalchemy import desc, or_, and_

from project_services.services.apikey_service import _generate_pv_api_key
from project_services.services.approve_service import (
    get_org_auto_config,
    add_approve,
    add_approved_record,
)
from project_services.config import (
    TOKEN_EXPIRE,
    ALLOW_MULTIPLE_LOGIN,
    IS_EMAIL,
    AUTH_URL,
)

from project_services.models.service import ServiceTable
from project_services.services.msg_service import send_request_msg
from project_services.database.pg_connection import DBSession
from project_services.utils.public_tools import (
    generate_ulid,
    result_json,
    RE_SUCCESS,
    RE_FAILED,
    RE_EXCEPT,
    get_md5,
    make_now_datetime,
    verify_request_secret,
)
from project_services.database.redis_connection import redis_connection_method
from project_services.services.os_logs import LogSprint
from project_services.models.user import (
    UsersTable,
    OrganizationsTable,
    UserRoleTable,
)
from project_services.utils.picture import create_validate_code

# 返回状态
from project_services.services.user_service import (
    get_token,
    generate_code,
    get_verify_sms_model,
    send_mail,
    token_decrypt,
    create_table_if_not_exists,
    token_auth,
    request_auth,
)


class Users(object):
    """
    用户管理类，提供用户相关的各种操作方法
    """

    def __init__(self):
        """
        初始化用户管理类

        初始化Redis连接和数据库会话
        """
        self._con = redis_connection_method()
        self.session01 = DBSession()

    def picture_verification(self):
        """
        获取图片验证码

        Returns:
            dict: 包含图片验证码信息的响应JSON，包括成功或失败状态和相应信息
        """
        try:
            picture_id = "pic_" + generate_ulid()  # 生成唯一id
            image, text = create_validate_code()  # 获取验证码和图片
            pic_info = json.dumps({"pic_code": text})
            image = image.decode("utf-8")  # 为了使用json传递，进行utf-8编码
            if self._con.setex(picture_id, 60 * 5, pic_info):  # 成功保存到redis
                info = {"picture_id": picture_id, "picture_code": image}
                return result_json(RE_SUCCESS, "成功获取图片", info)
            else:  # 获取失败
                return result_json(RE_FAILED, "获取失败")
        except Exception as e:
            print(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
            )
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取图片异常")

    def email_verify(self, body):
        """
        获取邮箱验证码

        Args:
            body (dict): 包含以下键的字典：
                - picture_id (str): 图片验证码的唯一标识ID
                - picture_code (str): 用户输入的图片验证码
                - user_email (str): 用户邮箱地址

        Returns:
            dict: 标准响应JSON，包含以下情况：
                - 成功：返回 RE_SUCCESS，提示“邮箱验证码发送成功”，并携带 email_id
                - 失败：返回 RE_FAILED，提示具体错误原因（如用户不存在、验证码错误等）
                - 异常：返回 RE_EXCEPT，提示“邮箱验证码发送异常”
        """
        try:
            picture_id = str(body["picture_id"])
            picture_code = str(body["picture_code"])
            email_id = "email_id_" + generate_ulid()  # 生成唯一id
            user_email = str(body["user_email"])
            result = (
                self.session01.query(UsersTable)
                .filter(
                    UsersTable.user_email == user_email, UsersTable.status != "deleted"
                )
                .first()
            )

            if result is not None:
                if result.status != "enable":
                    return result_json(RE_FAILED, "当前用户不可用")
            else:
                return result_json(RE_FAILED, "用户不存在")
            picture_data = self._con.get(picture_id)
            if picture_data is None:
                return result_json(RE_FAILED, "图片验证码已过期")
            picture_data = json.loads(picture_data.decode())
            if picture_data["pic_code"].upper() != picture_code.upper():
                return result_json(RE_FAILED, "验证码错误")
            if IS_EMAIL:
                email_code = generate_code()  # 随机验证码
                content = get_verify_sms_model(email_code)
                send_result = send_mail(
                    user_email, "翔明MCP服务平台验证码", content
                )  # 发送短信,暂未启用
            else:
                email_code = "555666"
                send_result = 1  # 默认发送成功
            self._con.delete(picture_id)
            if (
                send_result
            ):  # 发送短信成功，将验证码保存在redis中,使用手机号进行唯一标识
                email_sms_str = json.dumps({"code": email_code, "email": user_email})
                self._con.setex(email_id, 60 * 5, email_sms_str)
                LogSprint.info('\033[1;32m "{0}" \033[0m'.format("邮箱验证码发送成功"))
                return result_json(RE_SUCCESS, "邮箱验证码发送成功", email_id)
            else:
                LogSprint.info('\033[1;31m "{0}" \033[0m'.format("邮箱验证码发送失败"))
                return result_json(RE_FAILED, "邮箱验证码发送失败")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "邮箱验证码发送异常")
        finally:
            self.session01.close()

    def login(self, body):
        """登录

        尝试根据提供的用户邮箱和密码进行用户登录。如果用户不存在、被禁用或密码不正确，
        将返回相应的错误信息。如果登录成功，将生成一个JWT令牌，并根据配置允许或不允许
        多次登录。最终返回登录结果和令牌（如果成功）。

        参数:
        body (dict): 包含用户邮箱和密码的字典。

        返回:
        dict: 包含结果状态、消息和可能的令牌的字典。
        """
        try:
            # 提取并转换用户邮箱和密码为字符串
            user_email = str(body["user_email"])
            password = str(body["password"])
            user_info = (
                self.session01.query(UsersTable)
                .filter(UsersTable.user_email == user_email)
                .first()
            )

            if user_info is None:
                return result_json(RE_FAILED, "用户不存在")
            if user_info.status == "disable":
                return result_json(RE_FAILED, "用户已禁用")
            if user_info.status == "hide":
                return result_json(RE_FAILED, "用户不存在")
            # 调用统一登录认证服务
            login_url = AUTH_URL + "/AuthCenter/Login"
            response = request_auth(login_url, body)
            if response["status"] == 200:
                # 提取用户ID和生成JWT ID
                user_id = user_info.user_id
                jwt_id = generate_ulid()

                # 准备令牌数据，包括用户ID、用户名和JWT ID
                token_data = {
                    "user_id": user_info.user_id,
                    "user_name": user_info.user_name,
                    "jwt_id": jwt_id,
                }

                # 生成令牌
                token = get_token(token_data)

                # 根据配置决定是否允许多次登录，并相应地存储令牌
                if ALLOW_MULTIPLE_LOGIN:
                    self._con.setex(str(jwt_id) + "_" + "token", TOKEN_EXPIRE, token)
                else:
                    self._con.setex(str(user_id) + "_" + "token", TOKEN_EXPIRE, token)

                # 返回登录成功和令牌
                return result_json(RE_SUCCESS, "登录成功", token)
            else:
                return response
        except Exception as e:
            # 捕获异常并记录错误日志，返回登录异常的错误
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "登录异常")

        finally:
            # 关闭数据库会话
            self.session01.close()

    def registered_organizations(self, body):
        """注册组织

        Args:
            body (dict): 包含组织和用户信息的字典，包括组织名称、用户名、用户邮箱和密码等。

        Returns:
            dict: 注册结果的JSON响应，包括成功、失败或异常情况。
        """
        try:
            # 从请求体中提取必要信息
            org_name = body["org_name"]
            user_name = body["user_name"]
            user_email = body["user_email"]
            password = body["password"]
            confirm_password = body["confirm_password"]

            # 检查是否存在同名组织
            org = (
                self.session01.query(OrganizationsTable)
                .filter(OrganizationsTable.org_name == org_name)
                .first()
            )
            if org:
                return result_json(RE_FAILED, "组织已存在")

            # 检查用户邮箱是否已注册
            user = (
                self.session01.query(UsersTable)
                .filter(
                    UsersTable.user_email == user_email, UsersTable.status != "deleted"
                )
                .first()
            )
            if user:
                return result_json(RE_FAILED, "邮箱已存在")

            # 验证密码一致性
            if password != confirm_password:
                return result_json(RE_FAILED, "密码不一致")

            # 调用方法，获取是否开启了自动审批
            is_auto_approval = get_org_auto_config("org_register_auto")
            # is_auto_approval = True

            # 生成用户ID
            # user_id = generate_ulid()
            # 去统一认证平台先注册用户，获取user_id
            url = AUTH_URL + "/AuthCenter/RegisterUser"
            if is_auto_approval:
                data = {
                    "user_name": user_name,
                    "user_email": user_email,
                    "password": password,
                    "status": "enable",
                }
            else:
                data = {
                    "user_name": user_name,
                    "user_email": user_email,
                    "password": password,
                    "status": "deleted",
                }
            response = request_auth(url, data)
            if response["status"] == 200:
                user_id = response["data"]["user_id"]
            else:
                return response
            # 根据是否开启自动审批处理注册逻辑
            if is_auto_approval:
                # 生成组织ID
                org_id = generate_ulid()
                org_authorization_code = generate_ulid()
                user_authorization_code = generate_ulid()
                # 创建新组织

                self.session01.add(
                    OrganizationsTable(
                        org_id=org_id,
                        org_name=org_name,
                        status="enable",
                        create_by=user_id,
                        authorization_code=org_authorization_code,
                    )
                )
                self.session01.commit()

                # 创建新用户
                self.session01.add(
                    UsersTable(
                        user_id=user_id,
                        org_id=org_id,
                        user_name=user_name,
                        user_email=user_email,
                        password=password,
                        status="enable",
                        authorization_code=user_authorization_code,
                    )
                )
                self.session01.commit()

                # 为新用户分配组织管理员角色
                self.session01.add(
                    UserRoleTable(
                        user_id=user_id,
                        role_identity="org_admin",
                        role_name="组织管理员",
                        org_id=org_id,
                    )
                )
                self.session01.commit()

                # 添加审批记录
                add_approved_record(user_id, org_id, "org_register", body)

                # 创建用户分表
                create_table_if_not_exists(user_id)

                return result_json(RE_SUCCESS, "注册成功,请登录")
            else:
                # 如果未开启自动审批，创建用户但状态设为deleted
                user_authorization_code = generate_ulid()
                self.session01.add(
                    UsersTable(
                        user_id=user_id,
                        user_name=user_name,
                        user_email=user_email,
                        password=password,
                        status="deleted"
                    )
                )
                self.session01.commit()

                # 调用公共方法写入审批管理表
                body["user_id"] = user_id
                add_approve(user_id, "", "org_register", body)

                # 调用公共方法写入消息表
                send_request_msg("org_register")

                return result_json(RE_SUCCESS, "注册成功，请等待审批")
        except Exception as e:
            # 异常处理
            print(e)
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "注册组织失败")
        finally:
            # 关闭数据库会话
            self.session01.close()

    def logout(self, token):
        """
        退出登录

        Args:
            token: 用户登录令牌

        Returns:
            dict: 退出登录结果的响应JSON
        """
        try:
            decrypt_res = token_decrypt(token)
            if decrypt_res[0] == 1:
                result = decrypt_res[1]
                if ALLOW_MULTIPLE_LOGIN:
                    token_key = str(result["jwt_id"]) + "_" + "token"
                else:
                    token_key = str(result["user_id"]) + "_" + "token"
                self._con.delete(token_key)
                return result_json(RE_SUCCESS, "退出登录成功")
            else:
                return result_json(RE_SUCCESS, "退出登录成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_SUCCESS, "退出登录成功")

    def manage_reset_password(self, body):
        """
        管理员重置密码

        Args:
            body (dict): 包含重置密码信息的字典
                - user_id: 用户ID
                - password: 新密码
                - confirm_password: 确认新密码

        Returns:
            dict: 重置密码结果的响应JSON
        """
        try:
            user_id = body["user_id"]
            password = body["password"]
            confirm_password = body["confirm_password"]
            if password != confirm_password:
                return result_json(RE_FAILED, "密码不一致")
            user_info = (
                self.session01.query(UsersTable)
                .filter(UsersTable.user_id == user_id)
                .first()
            )
            if not user_info:
                return result_json(RE_FAILED, "用户不存在")
            user_info.password = password
            user_info.update_time = make_now_datetime()
            self.session01.commit()
            url = AUTH_URL + "/AuthCenter/UpdateUserInfo"
            res_data = {"user_id": user_id, "password": password, "type": "pwd"}
            response = request_auth(url, res_data)
            if response["status"] == 200:
                return result_json(RE_SUCCESS, "重置密码成功")
            else:
                return response
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "重置密码失败")
        finally:
            self.session01.close()

    def forget_password(self, body):
        """
        忘记密码

        Args:
            body (dict): 包含忘记密码信息的字典
                - user_email: 用户邮箱
                - email_id: 邮箱验证码ID
                - email_code: 邮箱验证码
                - password: 新密码
                - confirm_password: 确认新密码

        Returns:
            dict: 忘记密码重置结果的响应JSON
        """
        try:
            user_email = body["user_email"]
            email_id = str(body["email_id"])
            email_code = str(body["email_code"])
            password = body["password"]
            confirm_password = body["confirm_password"]
            user_info = (
                self.session01.query(UsersTable)
                .filter(
                    UsersTable.user_email == user_email, UsersTable.status != "deleted"
                )
                .first()
            )
            if user_info is None:
                return result_json(RE_FAILED, "用户不存在")
            if user_info.status == "disable":
                return result_json(RE_FAILED, "用户已禁用")
            if password != confirm_password:
                return result_json(RE_FAILED, "密码不一致")
            email_data = self._con.get(email_id)
            if email_data is None:
                return result_json(RE_FAILED, "邮箱验证码已过期")
            email_data = json.loads(email_data.decode())
            if email_data["code"] != email_code:
                return result_json(RE_FAILED, "邮箱验证码不正确")
            else:  # 删除邮件缓存
                self._con.delete(email_id)
            user_info.password = password
            self.session01.commit()
            url = AUTH_URL + "/AuthCenter/UpdateUserInfo"
            res_data = {
                "user_id": user_info.user_id,
                "password": password,
                "type": "pwd",
            }
            response = request_auth(url, res_data)
            if response["status"] == 200:
                return result_json(RE_SUCCESS, "修改密码成功")
            else:
                return response
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "修改密码失败")
        finally:
            self.session01.close()

    def modify_password(self, body):
        """
        修改密码

        Args:
            body (dict): 包含修改密码信息的字典
                - res_data: 包含用户信息的字典
                    - user_id: 用户ID
                - original_password: 原始密码
                - new_password: 新密码
                - confirm_password: 确认新密码

        Returns:
            dict: 修改密码结果的响应JSON
        """
        try:
            user_id = body["res_data"]["user_id"]
            original_password = body["original_password"]
            new_password = body["new_password"]
            confirm_password = body["confirm_password"]
            user = (
                self.session01.query(UsersTable)
                .filter(UsersTable.user_id == user_id)
                .first()
            )
            if get_md5(get_md5(original_password)) != user.password:
                return result_json(RE_FAILED, "原始密码错误")
            if new_password != confirm_password:
                return result_json(RE_FAILED, "密码不一致")
            user.password = get_md5(get_md5(new_password))
            self.session01.commit()
            url = AUTH_URL + "/AuthCenter/UpdateUserInfo"
            res_data = {"user_id": user_id, "password": new_password, "type": "pwd"}
            response = request_auth(url, res_data)
            if response["status"] == 200:
                return result_json(RE_SUCCESS, "修改密码成功")
            else:
                return response
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "修改密码失败")
        finally:
            self.session01.close()

    def get_user_info(self, body):
        """
        获取用户信息

        Args:
            body (dict): 包含用户信息的字典
                - res_data: 用户详细信息

        Returns:
            dict: 获取用户信息结果的响应JSON
        """
        try:
            return result_json(RE_SUCCESS, "ok", body["res_data"])
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取用户信息失败")

    def create_user(self, body):
        """
        创建用户

        Args:
            body (dict): 包含创建用户信息的字典
                - user_name: 用户名
                - user_email: 用户邮箱
                - password: 密码
                - roles: 用户角色列表
                - res_data: 包含组织信息的字典
                    - org_info: 组织信息
                        - org_id: 组织ID

        Returns:
            dict: 创建用户结果的响应JSON
        """
        try:
            user_name = body["user_name"]
            user_email = body["user_email"]
            password = body["password"]
            # confirm_password = body["confirm_password"]
            roles = body["roles"]
            org_id = body["res_data"]["org_info"]["org_id"]
            # if password != confirm_password:
            #     return result_json(RE_FAILED, "密码不一致")
            is_user = (
                self.session01.query(UsersTable)
                .filter(
                    UsersTable.user_email == user_email, UsersTable.status != "deleted"
                )
                .first()
            )
            if is_user:
                return result_json(RE_FAILED, "邮箱已存在")
            user_id = generate_ulid()
            url = AUTH_URL + "/AuthCenter/RegisterUser"
            res_data = {"user_name": user_name, "phone": "", "user_email": user_email, "password": password}
            response = request_auth(url, res_data)
            if response["status"] == 200:
                user_id = response["data"]["user_id"]
            else:
                return response
            user_authorization_code = generate_ulid()
            self.session01.add(UsersTable(
                user_id=user_id,
                org_id=org_id,
                user_name=user_name,
                user_email=user_email,
                password=password,
                status="enable",
                authorization_code=user_authorization_code
            ))
            self.session01.commit()
            for item in roles:
                self.session01.add(UserRoleTable(
                    role_identity=item["role_identity"],
                    role_name=item["role_name"],
                    user_id=user_id,
                    org_id=org_id
                ))
                self.session01.commit()
            #创建用户分表
            create_table_if_not_exists(user_id)
            return result_json(RE_SUCCESS, "创建用户成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_FAILED, "创建用户失败")
        finally:
            self.session01.close()

    def batch_add_user(self, body):
        """
        批量添加用户

        Args:
            body (dict): 包含批量添加用户信息的字典
                - user_data: 用户数据列表，每个用户包含以下信息
                    - user_name: 用户名
                    - user_email: 用户邮箱
                    - password: 密码
                    - roles: 用户角色列表

        Returns:
            dict: 批量添加用户结果的响应JSON
        """
        try:
            user_data = body["user_data"]
            for item in user_data:
                user_email = item["user_email"]
                user_name = item["user_name"]
                password = item["password"]
                roles = item["roles"]
                is_user = (
                    self.session01.query(UsersTable)
                    .filter(
                        UsersTable.user_email == user_email,
                        UsersTable.status != "deleted",
                    )
                    .first()
                )
                if is_user:
                    return result_json(RE_FAILED, "{} 邮箱已存在".format(user_email))
                url = AUTH_URL + "/AuthCenter/RegisterUser"
                response = request_auth(
                    url,
                    {
                        "user_email": user_email,
                        "user_name": user_name,
                        "password": password,
                        "phone": "",
                        "status": "enable",
                    },
                )
                if response["status"] != 200:
                    return response
                else:
                    user_id = generate_ulid()
                    org_id = generate_ulid()
                    user_authorization_code = generate_ulid()
                    self.session01.add(
                        UsersTable(
                            user_id=user_id,
                            org_id=org_id,
                            user_name=user_name,
                            user_email=user_email,
                            password=password,
                            status="enable",
                            create_date=make_now_datetime(),
                            authorization_code=user_authorization_code,
                        )
                    )
                    self.session01.commit()
                    for item in roles:
                        self.session01.add(
                            UserRoleTable(
                                role_identity=item["role_identity"],
                                role_name=item["role_name"],
                                user_id=user_id,
                                org_id=org_id,
                            )
                        )
                        self.session01.commit()
                    # 创建用户分表
                    create_table_if_not_exists(user_id)
            return result_json(RE_SUCCESS, "批量添加用户成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "批量添加用户失败")
        finally:
            self.session01.close()

    def user_list(self, body):
        """
        获取用户列表

        Args:
            body (dict): 包含查询条件的字典
                - indexs: 索引条件
                    - search: 搜索关键词
                    - status: 用户状态
                    - role: 角色条件
                - res_data: 包含当前用户信息的字典
                    - org_info: 组织信息
                        - org_id: 组织ID
                    - role_info: 角色信息列表
                - page: 页码
                - page_size: 每页大小

        Returns:
            dict: 用户列表查询结果的响应JSON，包含分页信息和用户列表
        """
        try:
            indexs = body["indexs"]
            search = indexs["search"]
            status = indexs["status"]
            search_role = indexs["role"]
            org_id = body["res_data"]["org_info"]["org_id"]
            role = body["res_data"]["role_info"]
            role_identity = [item["role_identity"] for item in role]
            page = body["page"]
            page_size = body["page_size"]
            page_num = (page - 1) * page_size
            if "admin" in role_identity:  # 超级管理员
                query = self.session01.query(UsersTable).filter(
                    and_(UsersTable.status != "deleted", UsersTable.status != "hide")
                )
            else:
                query = self.session01.query(UsersTable).filter(
                    UsersTable.status != "deleted", UsersTable.org_id == org_id
                )
            if search:
                query = query.filter(
                    or_(
                        UsersTable.user_name.like("%" + search + "%"),
                        (UsersTable.user_email.like("%" + search + "%")),
                    )
                )
            if status:
                query = query.filter(UsersTable.status == status)
            if search_role:
                user_role = (
                    self.session01.query(UserRoleTable)
                    .filter(UserRoleTable.role_identity.in_(search_role))
                    .all()
                )
                user_ids = [item.user_id for item in user_role]
                query = query.filter(UsersTable.user_id.in_(user_ids))
            user_list = []
            user_query = (
                query.order_by(desc(UsersTable.create_at))
                .offset(page_num)
                .limit(page_size)
                .all()
            )
            for item in user_query:
                org = (
                    self.session01.query(OrganizationsTable)
                    .filter(OrganizationsTable.org_id == item.org_id)
                    .first()
                )
                org_name = org.org_name if org else ""
                role = (
                    self.session01.query(UserRoleTable)
                    .filter(UserRoleTable.user_id == item.user_id)
                    .all()
                )
                role_info = [
                    {"role_identity": item.role_identity, "role_name": item.role_name}
                    for item in role
                ]
                user_info = {
                    "user_id": item.user_id,
                    "user_name": item.user_name,
                    "user_email": item.user_email,
                    "org_id": item.org_id,
                    "org_name": org_name,
                    "role_info": role_info,
                    "status": item.status,
                    "create_date": item.create_date,
                }
                user_list.append(user_info)
            res_data = {}
            res_data["page"] = page
            res_data["page_size"] = page_size
            res_data["total"] = query.count()
            res_data["records"] = user_list
            return result_json(RE_SUCCESS, "获取用户列表成功", res_data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取用户列表失败")
        finally:
            self.session01.close()

    def update_user_role(self, body):
        """
        修改用户角色

        Args:
            body (dict): 包含修改用户角色信息的字典
                - user_id: 用户ID
                - roles: 新的角色列表

        Returns:
            dict: 修改用户角色结果的响应JSON
        """
        try:
            user_id = body["user_id"]
            roles = body["roles"]
            self.session01.query(UserRoleTable).filter(
                UserRoleTable.user_id == user_id
            ).delete()
            for item in roles:
                self.session01.add(
                    UserRoleTable(
                        role_identity=item["role_identity"],
                        role_name=item["role_name"],
                        user_id=user_id,
                    )
                )
                self.session01.commit()
            return result_json(RE_SUCCESS, "修改用户角色成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "修改用户角色失败")
        finally:
            self.session01.close()

    def delete_user(self, body):
        """
        删除用户

        Args:
            body (dict): 包含删除用户信息的字典
                - user_id: 用户ID

        Returns:
            dict: 删除用户结果的响应JSON
        """
        try:
            user_id = body["user_id"]
            user = (
                self.session01.query(UsersTable)
                .filter(UsersTable.user_id == user_id)
                .first()
            )
            user.status = "deleted"
            self.session01.commit()
            # 删除用户绑定的角色
            self.session01.query(UserRoleTable).filter(
                UserRoleTable.user_id == user_id
            ).delete()
            self.session01.commit()
            return result_json(RE_SUCCESS, "删除用户成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "删除用户失败")
        finally:
            self.session01.close()

    def update_user_status(self, body):
        """
        修改用户状态

        Args:
            body (dict): 包含修改用户状态信息的字典
                - res_data: 包含当前用户信息的字典
                    - user_id: 当前用户ID
                - user_id: 要修改状态的用户ID
                - status: 新的状态

        Returns:
            dict: 修改用户状态结果的响应JSON
        """
        try:
            res_user_id = body["res_data"]["user_id"]
            user_id = body["user_id"]
            status = body["status"]
            user = (
                self.session01.query(UsersTable)
                .filter(UsersTable.user_id == user_id)
                .first()
            )
            user.status = status
            if res_user_id == user_id:
                return result_json(RE_FAILED, "用户不能修改当前登录账号状态")
            if status == "enable":
                user.disable_by = None
            elif status == "disable":
                user.disable_by = body["res_data"]["user_id"]
            self.session01.commit()
            res_data = {"status": status}
            return result_json(RE_SUCCESS, "修改用户状态成功", res_data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "修改用户状态失败", {})
        finally:
            self.session01.close()

    def create_organizations(self, body):
        """
        创建组织

        Args:
            body (dict): 包含创建组织信息的字典
                - org_name: 组织名称
                - user_email: 管理员邮箱
                - password: 管理员密码
                - user_name: 管理员用户名
                - res_data: 包含创建用户信息的字典
                    - user_id: 创建者ID

        Returns:
            dict: 创建组织结果的响应JSON
        """
        try:
            org_id = generate_ulid()
            org_name = body["org_name"]
            user_email = body["user_email"]
            password = body["password"]
            user_name = body["user_name"]
            create_user_id = body["res_data"]["user_id"]
            org = (
                self.session01.query(OrganizationsTable)
                .filter(OrganizationsTable.org_name == org_name)
                .first()
            )
            if org:
                return result_json(RE_EXCEPT, "组织已存在")
            user = (
                self.session01.query(UsersTable)
                .filter(
                    UsersTable.user_email == user_email, UsersTable.status != "deleted"
                )
                .first()
            )
            if user:
                return result_json(RE_EXCEPT, "管理员邮箱已存在")
            user_id = generate_ulid()
            self.session01.add(
                UsersTable(
                    user_id=user_id,
                    user_name=user_name,
                    user_email=user_email,
                    password=password,
                    org_id=org_id,
                    status="enable",
                )
            )
            self.session01.commit()
            self.session01.add(
                OrganizationsTable(
                    org_id=org_id,
                    org_name=org_name,
                    status="enable",
                    create_by=create_user_id,
                )
            )
            self.session01.commit()
            self.session01.add(
                UserRoleTable(
                    role_identity="org_admin",
                    role_name="组织管理员",
                    user_id=user_id,
                    org_id=org_id,
                )
            )
            self.session01.commit()
            # 创建用户分表
            create_table_if_not_exists(user_id)
            return result_json(RE_SUCCESS, "创建组织成功")
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "创建组织失败")
        finally:
            self.session01.close()

    def get_organizations_list(self, body):
        """
        获取组织列表

        Args:
            body (dict): 包含查询条件的字典
                - indexs: 索引条件
                    - org_name: 组织名称
                    - status: 组织状态
                - res_data: 包含当前用户信息的字典
                    - org_info: 组织信息
                        - org_id: 组织ID
                    - role_info: 角色信息列表
                - page: 页码
                - page_size: 每页大小

        Returns:
            dict: 组织列表查询结果的响应JSON，包含分页信息和组织列表
        """
        try:
            indexs = body["indexs"]
            org_name = indexs["org_name"]
            status = indexs["status"]
            org_id = body["res_data"]["org_info"]["org_id"]
            role = body["res_data"]["role_info"]
            role_identity = [item["role_identity"] for item in role]
            page = body["page"]
            page_size = body["page_size"]
            page_num = (page - 1) * page_size
            if "admin" in role_identity:  # 超级管理员
                query = self.session01.query(OrganizationsTable)
            else:
                query = self.session01.query(OrganizationsTable).filter(
                    OrganizationsTable.org_id == org_id
                )
            if org_name:
                query = query.filter(
                    OrganizationsTable.org_name.like("%" + org_name + "%")
                )
            if status:
                query = query.filter(OrganizationsTable.status == status)
            org_list = []
            org_query = (
                query.order_by(desc(OrganizationsTable.create_at))
                .offset(page_num)
                .limit(page_size)
                .all()
            )
            for item in org_query:
                org_admin = []
                admin_email = []
                service_provider = []
                service_provider_email = []
                org_users = (
                    self.session01.query(UsersTable)
                    .filter(UsersTable.org_id == item.org_id)
                    .all()
                )
                for obj in org_users:
                    org_admin_role = (
                        self.session01.query(UserRoleTable)
                        .filter(
                            UserRoleTable.user_id == obj.user_id,
                            UserRoleTable.role_identity == "org_admin",
                        )
                        .first()
                    )
                    if org_admin_role:
                        org_admin.append(obj.user_name)
                        admin_email.append(obj.user_email)
                    service_provider_role = (
                        self.session01.query(UserRoleTable)
                        .filter(
                            UserRoleTable.user_id == obj.user_id,
                            UserRoleTable.role_identity == "service_provider",
                        )
                        .first()
                    )
                    if service_provider_role:
                        service_provider.append(obj.user_name)
                        service_provider_email.append(obj.user_email)
                org_info = {
                    "org_id": item.org_id,
                    "org_name": item.org_name,
                    "status": item.status,
                    "create_date": item.create_date,
                    "org_admin": org_admin,
                    "admin_email": admin_email,
                    "service_provider": service_provider,
                    "service_provider_email": service_provider_email,
                }
                org_list.append(org_info)
            res_data = {}
            res_data["page"] = page
            res_data["page_size"] = page_size
            res_data["total"] = query.count()
            res_data["records"] = org_list
            return result_json(RE_SUCCESS, "获取组织列表成功", res_data)
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取组织列表失败")
        finally:
            self.session01.close()

    def update_organizations_status(self, body):
        """更新组织状态

        根据传入的组织状态（启用或停用），更新组织内的用户和Mcp服务的状态

        参数:
        body (dict): 包含组织ID和状态的字典
            - "org_id": 组织ID
            - "status": 组织状态，"enable" 为启用，"disable" 为停用
            - "res_data": 包含用户ID的字典
                - "user_id": 用户ID，用于记录停用操作的执行人

        返回:
        dict: 更新组织状态后的结果JSON
        """
        try:
            # 提取组织ID和状态
            org_id = body["org_id"]
            status = body["status"]
            user_id = body["res_data"]["user_id"]

            # 根据状态更新用户和Mcp服务的状态
            if status == "enable":
                # 将用户表里面停用人为空的用户置为启用
                self.session01.query(UsersTable).filter(
                    UsersTable.org_id == org_id,
                    UsersTable.status == "disable",
                    UsersTable.disable_by.is_(None),
                ).update({"status": "enable"})
                self.session01.commit()
                # 将mcp服务表里面停用人为空且状态为停用状态的mcp服务置为启用
                self.session01.query(ServiceTable).filter(
                    ServiceTable.org_id == org_id,
                    ServiceTable.status == "OFFLINE",
                    ServiceTable.disable_by.is_(None),
                ).update({"status": "ONLINE"})
                self.session01.commit()
                res_data = {"status": status}
                return result_json(RE_SUCCESS, "启用组织成功", res_data)
            elif status == "disable":
                # 将用户表该组织用户置为停用
                self.session01.query(UsersTable).filter(
                    UsersTable.org_id == org_id, UsersTable.status == "enable"
                ).update({"status": "disable"})
                self.session01.commit()
                # 将mcp服务表该组织的mcp服务置为停用
                self.session01.query(ServiceTable).filter(
                    ServiceTable.org_id == org_id,
                    ServiceTable.status == "ONLINE",
                ).update({"status": "OFFLINE", "disable_by": user_id})
                self.session01.commit()
                res_data = {"status": status}
                return result_json(RE_SUCCESS, "停用组织成功", res_data)
            else:
                # 状态值错误处理
                return result_json(RE_FAILED, "状态错误", {})
        except Exception as e:
            # 异常处理，记录日志并返回错误信息
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "更新组织状态失败", {})
        finally:
            # 关闭数据库会话
            self.session01.close()

    def get_user_authorization_code(self, body):
        """获取用户授权码

        根据传入的用户ID，返回该用户的授权码

        参数:
        body (dict): 包含用户ID的字典
            - "user_id": 用户ID

        返回:
        dict: 包含用户授权码的字典
        """
        try:
            # 获取用户ID
            user_id = body["res_data"]["user_id"]
            # 查询用户表，获取用户授权码
            user = (
                self.session01.query(UsersTable)
                .filter(UsersTable.user_id == user_id)
                .first()
            )
            if user:
                # 返回用户授权码
                return result_json(
                    RE_SUCCESS,
                    "获取用户授权码成功",
                    {"authorization_code": user.authorization_code},
                )
            else:
                # 用户不存在处理
                return result_json(RE_FAILED, "用户不存在", {})
        except Exception as e:
            # 异常处理，记录日志并返回错误信息
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取用户授权码失败", {})
        finally:
            # 关闭数据库会话
            self.session01.close()

    def get_org_authorization_code(self, body):
        """获取组织授权码

        根据传入的组织ID，返回该组织的授权码

        参数:
        body (dict): 包含组织ID的字典
            - "org_id": 组织ID

        返回:
        dict: 包含组织授权码的字典
        """
        try:
            # 获取组织ID
            org_id = body["res_data"]["org_info"]["org_id"]
            # 获取组织授权码
            org = (
                self.session01.query(OrganizationsTable)
                .filter(OrganizationsTable.org_id == org_id)
                .first()
            )
            if org:
                # 返回组织授权码
                return result_json(
                    RE_SUCCESS,
                    "获取组织授权码成功",
                    {"authorization_code": org.authorization_code},
                )
            else:
                # 组织不存在处理
                return result_json(RE_FAILED, "组织不存在", {})
        except Exception as e:
            # 异常处理，记录日志并返回错误信息
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "获取用户授权码失败", {})
        finally:
            # 关闭数据库会话
            self.session01.close()

    def create_hide_user(self,body):
        """
        创建隐藏用户

        Args:
            body: 请求数据，包含用户ID等字段

        Returns:
            bool: 操作结果，True 创建成功  False 创建失败
        """
        try:
            sign = verify_request_secret(body)
            if sign == False:
                return result_json(RE_EXCEPT, "请求不合法")
            user_email = body['user_email']
            password = body['password']
            user_name = body['user_name']
            user_id = body.get('user_id','')
            if not user_id:
                user_id = generate_ulid()
            org = self.session01.query(OrganizationsTable).filter(OrganizationsTable.org_name=='PV-org').first()
            self.session01.add(UsersTable(
                user_id=user_id,
                user_name=user_name,
                user_email=user_email,
                password=password,
                status="hide",
                org_id=org.org_id if org else "01kd4cedzx2sjmt42c4jsc1jet11",
            ))
            self.session01.commit()
            api_key = _generate_pv_api_key(user_id,"")
            return result_json(RE_SUCCESS, "创建隐藏用户成功", {"hide_user_id": user_id,"api_key":api_key})
        except Exception as e:
            LogSprint.error("\033[1;31m An error occurred in %s at line %d: %s\033[0m", __file__,
                            traceback.extract_stack()[-1].lineno, str(e), exc_info=True)
            return result_json(RE_EXCEPT, "创建隐藏用户失败",{})
        finally:
            self.session01.close()

    def delete_hide_user(self,body):
        """
        删除隐藏用户
        """
        try:
            sign = verify_request_secret(body)
            if sign == False:
                return result_json(RE_EXCEPT, "请求不合法")
            user_id = body['user_id']
            self.session01.query(UsersTable).filter(UsersTable.user_id==user_id, UsersTable.status=="hide").delete()
            self.session01.commit()
            return result_json(RE_SUCCESS, "删除隐藏用户成功",{"user_id":user_id})
        except Exception as e:
            LogSprint.error("\033[1;31m An error occurred in %s at line %d: %s\033[0m", __file__,
                            traceback.extract_stack()[-1].lineno, str(e), exc_info=True)
            return result_json(RE_EXCEPT, "删除隐藏用户失败",{})
        finally:
            self.session01.close()

    def is_exit_authorization_code(self, body):
        """
        判断授权码是否存在

        Args:
            body: 请求数据，包含授权码

        Returns:
            bool: 操作结果，True 存在  False 不存在
        """
        try:
            sign = verify_request_secret(body)
            if sign == False:
                return result_json(RE_EXCEPT, "请求不合法")
            authorization_code = body["authorization_code"]
            org = (
                self.session01.query(OrganizationsTable)
                .filter(OrganizationsTable.authorization_code == authorization_code)
                .first()
            )
            if org:
                return result_json(RE_SUCCESS, "授权码存在", {"org_name": org.org_name})
            else:
                return result_json(RE_FAILED, "授权码不存在", {})
        except Exception as e:
            LogSprint.error(
                "\033[1;31m An error occurred in %s at line %d: %s\033[0m",
                __file__,
                traceback.extract_stack()[-1].lineno,
                str(e),
                exc_info=True,
            )
            return result_json(RE_EXCEPT, "判断授权码是否存在失败", {})
        finally:
            self.session01.close()
