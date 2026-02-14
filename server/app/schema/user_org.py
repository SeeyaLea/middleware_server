"""
面向应用层调用的数据对象
author: lidd
version: 2026-02-10
"""
from pydantic import BaseModel


class LoginRequest(BaseModel):
    """登录请求"""
    user_email: str
    password: str

class LoginResponse(BaseModel):
    """退出登录请求"""
    token: str


class RegisterUserRequest(BaseModel):
    """用户注册请求"""
    user_name: str
    user_email: str
    password: str
    org_id: str


class ChangePasswordRequest(BaseModel):
    user_id: str
    old_password: str
    new_password: str


class ResetPasswordRequest(BaseModel):
    user_email: str
    verification_code: str
    new_password: str


class DeleteUserRequest(BaseModel):
    operator_id: str
    target_user_id: str


class AssignRoleRequest(BaseModel):
    operator_id: str
    target_user_id: str
    role_identity: str
    role_name: str


class UserInfo(BaseModel):
    user_id: str
    user_name: str
    user_email: str
    org_id: str
    status: str
    roles: list[str]




__all__ = [
    "LoginRequest",
    "LoginResponse",
    "RegisterUserRequest",
    "ChangePasswordRequest",
    "ResetPasswordRequest",
    "DeleteUserRequest",
    "AssignRoleRequest",
    "UserInfo",

]
