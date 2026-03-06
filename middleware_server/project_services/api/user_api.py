"""
author: WuZhengJin
date: 2025/12/09
用户管理模块 api
    提供用户相关的各种操作方法，包括：
    - 用户登录、注册、退出
    - 密码重置、修改密码
    - 用户信息管理
    - 组织管理
    - 角色管理
"""

import json
from tornado import web
from concurrent.futures import ThreadPoolExecutor
from tornado.concurrent import run_on_executor

from project_services.services.user_service import check_permission
from project_services.services.os_logs import generate_logs
from project_services.views.user_view import Users


class PictureVerification(web.RequestHandler):
    """获取图形验证码"""

    executor = ThreadPoolExecutor(10)  # 线程池

    @run_on_executor
    def get(self):
        try:
            self.set_header("Connection", "close")
            self.set_header("Server", "TornadoServer/5.0.2")
            self.set_header("Content-type", "application/json")
            result_json = Users().picture_verification()
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "获取图形验证码异常"}
            )
            self.write(res_json)


class EmailVerify(web.RequestHandler):
    """获取邮箱验证码"""

    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="EmailVerify")
            res_json = Users().email_verify(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "获取邮箱验证码异常"}
            )
            self.write(res_json)


class Login(web.RequestHandler):
    """管理端登录"""

    interval = 1
    executor = ThreadPoolExecutor(10)  # 线程池

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="Login")
            res_json = Users().login(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "登录失败"}
            )
            self.write(result_json)


class RegisteredOrganizations(web.RequestHandler):
    """注册组织"""

    interval = 1
    executor = ThreadPoolExecutor(10)  # 线程池

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="RegisteredUser")
            res_json = Users().registered_organizations(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "注册失败"}
            )
            self.write(result_json)


class Logout(web.RequestHandler):
    """退出登录"""

    interval = 1
    executor = ThreadPoolExecutor(5)  # 线程池

    @run_on_executor
    def get(self):
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/5.0.2")
        self.set_header("Content-type", "application/json")
        try:
            token = self.request.headers["token"]
            result_json = Users().logout(token)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "退出登录异常"}
            )
            self.write(res_json)


class ForgetPassword(web.RequestHandler):
    """忘记密码"""

    interval = 1
    executor = ThreadPoolExecutor(10)  # 线程池

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="ForgetPassword")
            res_json = Users().forget_password(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "重置密码失败"}
            )
            self.write(result_json)


class ManageResetPassword(web.RequestHandler):
    """管理端重置密码"""

    interval = 1
    executor = ThreadPoolExecutor(10)  # 线程池

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="ManageResetPassword")
            res_json = Users().manage_reset_password(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "管理员重置密码失败"}
            )
            self.write(result_json)


class ModifyPassword(web.RequestHandler):
    """修改密码"""

    interval = 1
    executor = ThreadPoolExecutor(10)  # 线程池

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="ModifyPassword")
            res_json = Users().modify_password(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "修改密码失败"}
            )
            self.write(result_json)


class UserInfo(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="UserInfo")
            res_json = Users().get_user_info(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "获取用户信息失败"}
            )
            self.write(res_json)


class CreateUser(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="CreateUser")
            res_json = Users().create_user(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "创建用户失败"}
            )
            self.write(res_json)


class BatchAddUser(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="BatchAddUser")
            res_json = Users().batch_add_user(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "创建用户失败"}
            )
            self.write(res_json)


class UserList(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="UserList")
            res_json = Users().user_list(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "获取用户列表失败"}
            )
            self.write(res_json)


class UpdateUserRole(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="UpdateUser")
            res_json = Users().update_user_role(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "更新用户信息失败"}
            )
            self.write(res_json)


class DeleteUser(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="DeleteUser")
            res_json = Users().delete_user(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "删除用户失败"}
            )
            self.write(res_json)


class UpdateUserStatus(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="UpdateUserStatus")
            res_json = Users().update_user_status(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "修改用户状态失败"}
            )
            self.write(res_json)


class CreateOrganizations(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="CreateOrganizations")
            res_json = Users().create_organizations(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "创建组织失败"}
            )
            self.write(res_json)


class GetOrganizationsList(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="GetOrganizationsList")
            res_json = Users().get_organizations_list(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "获取组织列表失败"}
            )
            self.write(res_json)


class UpdateOrganizationsStatus(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="UpdateOrganizationsStatus")
            res_json = Users().update_organizations_status(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "获取组织列表失败"}
            )
            self.write(res_json)


class GetUserAuthorizationCode(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="GetUserAuthorizationCode")
            res_json = Users().get_user_authorization_code(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "获取用户授权码失败"}
            )
            self.write(res_json)


class GetOrgAuthorizationCode(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="GetOrgAuthorizationCode")
            res_json = Users().get_org_authorization_code(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "获取组织授权码失败"}
            )
            self.write(res_json)


class CreateHideUser(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="CreateHideUser")
            res_json = Users().create_hide_user(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "获取组织授权码失败"}
            )
            self.write(res_json)


class DeleteHideUser(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.1')
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="DeleteHideUser")
            res_json = Users().delete_hide_user(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps({"status": 202, "data": None, "message": "删除隐藏用户失败"})
            self.write(res_json)

class IsExitAuthorizationCode(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.1")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="IsExitAuthorizationCode")
            res_json = Users().is_exit_authorization_code(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "判断授权码是否存在失败"}
            )
            self.write(res_json)
