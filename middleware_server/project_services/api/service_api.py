"""
author:jiaodc
date:2025/11/19
"""

from concurrent.futures import ThreadPoolExecutor
import json
from typing import Optional, Awaitable

from requests import delete
from pydantic import ValidationError
from tornado import web
from tornado.concurrent import run_on_executor

from project_services.views.service_view import ServiceView, ExtCallServiceView
from project_services.utils.public_tools import (
    verify_request_secret,
    RETURN_EXCEPT,
)
from project_services.services.os_logs import generate_logs, LogSprint
from project_services.services.user_service import check_permission
from project_services.schema import service as service_schema
from project_services.utils.public_tools import (
    RE_FAILED,
    result_json,
    RE_SUCCESS,
)


class BaseHandler(web.RequestHandler):
    """基础Handler，处理抽象方法"""

    def data_received(self, chunk: bytes) -> Optional[Awaitable[None]]:
        pass

    def _validate_body(self, model_class):
        """验证请求参数"""
        try:
            return model_class(**json.loads(self.request.body)), None
        except ValidationError as validation_error:
            LogSprint.error("参数验证失败: %s", validation_error.errors())
            return None, validation_error.errors()


class Service(BaseHandler):
    """添加服务"""

    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        """添加服务"""
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            # generate_logs(self.request.body, api_name="AddService")
            request, error = self._validate_body(service_schema.AddServiceRequest)

            if error:
                self.write(result_json(RE_FAILED, f"参数验证失败: {error}"))
                self.finish()

            result = ServiceView().add_service(request)
            self.write(result)

        except Exception as e:
            generate_logs(e, log_type="except")
            result = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result)
            self.finish()

    @run_on_executor
    def put(self):
        """更新服务"""
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="UpdateService")
            result_json = ServiceView().update_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)

    @run_on_executor
    def delete(self):
        """删除服务"""
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="DeleteService")
            result_json = ServiceView().delete_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


# class DeleteService(BaseHandler):
#     """删除服务"""

#     nterval = 1
#     executor = ThreadPoolExecutor(10)

#     def prepare(self):
#         permission = check_permission(self.request)
#         if not permission[0]:
#             self.write(json.dumps({"status": 209, "message": permission[1]}))
#             self.finish()

#     @run_on_executor
#     def post(self):
#         self.set_header("Content-type", "application/json")
#         self.set_header("Connection", "close")
#         self.set_header("Server", "TornadoServer/6.4")
#         try:
#             data = json.loads(self.request.body)  # 获得请求参数
#             generate_logs(data, api_name="DeleteService")
#             result_json = ServiceView().delete_service(data)
#             self.write(result_json)
#         except Exception as e:
#             generate_logs(e, log_type="except")  # 添加系统日志
#             result_json = json.dumps(
#                 {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
#             )
#             self.write(result_json)


# class UpdateService(BaseHandler):
#     """更新服务"""

#     interval = 1
#     executor = ThreadPoolExecutor(10)

#     def prepare(self):
#         permission = check_permission(self.request)
#         if not permission[0]:
#             self.write(json.dumps({"status": 209, "message": permission[1]}))
#             self.finish()

#     @run_on_executor
#     def post(self):
#         self.set_header("Content-type", "application/json")
#         self.set_header("Connection", "close")
#         self.set_header("Server", "TornadoServer/6.4")
#         try:
#             data = json.loads(self.request.body)  # 获得请求参数
#             generate_logs(data, api_name="UpdateService")
#             result_json = ServiceView().update_service(data)
#             self.write(result_json)
#         except Exception as e:
#             generate_logs(e, log_type="except")  # 添加系统日志
#             result_json = json.dumps(
#                 {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
#             )
#             self.write(result_json)


class GetServiceList(BaseHandler):
    """获取服务列表"""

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
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="GetServiceList")
            result_json = ServiceView().get_service_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class GetServiceDetail(BaseHandler):
    """获取服务详情"""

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
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="GetServiceDetail")
            result_json = ServiceView().get_service_detail(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class PingServiceTest(BaseHandler):
    """服务联通测试"""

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
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="PingServiceTest")
            result_json = ServiceView().ping_service_test(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class StartOrStopService(BaseHandler):
    """服务启停"""

    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def put(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="StartOrStopService")
            result_json = ServiceView().start_or_stop_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class MaintenanceService(BaseHandler):
    """服务维护"""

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
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="MaintenanceService")
            result_json = ServiceView().start_or_stop_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class ApprovalService(BaseHandler):
    """服务审核"""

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
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="ApprovalService")
            result_json = ServiceView().approval_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class SubscribeService(BaseHandler):
    """订阅服务"""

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
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="SubscribeService")
            result_json = ServiceView().user_subscribe_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)

    @run_on_executor
    def delete(self, service_id):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body) if self.request.body else {}
            data["service_id"] = int(service_id)
            generate_logs(data, api_name="UnSubscribeService")
            result_json = ServiceView().user_cancel_subscribe_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class ServiceMarketList(BaseHandler):
    """服务市场列表"""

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
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="ServiceMarketList")
            result_json = ServiceView().service_market_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


# 我的订阅 ：列表、
class MySubscribeList(BaseHandler):  # 订阅 服务列表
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
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="MySubscribeList")
            result_json = ServiceView().my_subscribe_service_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class GetMcpToolsList(BaseHandler):  # mcp 工具列表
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
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="GetMcpToolsList")
            result_json = ServiceView().get_tool_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


# 添加标签
class ServiceTags(BaseHandler):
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
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="AddServiceTags")
            result_json = ServiceView().add_service_tag(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)

    @run_on_executor
    def delete(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="DeleteServiceTags")
            result_json = ServiceView().delete_service_tag(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)



class GetServiceTagsList(BaseHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            # self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.write({"status": 209, "message": permission[1]})
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="GetServiceTagsList")
            result_json = ServiceView().get_service_tag_list(data)
            # result_json = get_service_tag_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class TagGroup(BaseHandler):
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
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="AddTagGroup")
            result_json = ServiceView().add_tag_group(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            self.write(json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            ))

    @run_on_executor
    def delete(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="DeleteTagGroup")
            result_json = ServiceView().delete_tag_group(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            self.write(json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            ))

    @run_on_executor
    def get(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="GetTagGroup")
            result_json = ServiceView().get_tag_group(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            self.write(json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            ))


class PvUserGetMcpList(BaseHandler):  # pv 用户端获取mcp列表
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            if not verify_request_secret(data):
                self.write(RETURN_EXCEPT)
                self.finish()
            generate_logs(data, api_name="PvUserGetMcpList")
            result_json = ExtCallServiceView().get_subscribe_mcp_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class GetPublicServiceList(BaseHandler):  # 公开mcp的列表
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            if not verify_request_secret(data):
                self.write(RETURN_EXCEPT)
                self.finish()
            generate_logs(data, api_name="GetPublicServiceList")
            result_json = ExtCallServiceView().get_public_service_list2(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class PvSubscribeMcp(BaseHandler):  # mcp订阅
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def get(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            if not verify_request_secret(data):
                self.write(RETURN_EXCEPT)
                self.finish()
            generate_logs(data, api_name="PvSubscribeMcp")
            result_json = ExtCallServiceView().pv_subscribe_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class PvUnsubscribeMcp(BaseHandler):  # 取消mcp订阅
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def get(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            if not verify_request_secret(data):
                self.write(RETURN_EXCEPT)
                self.finish()
            generate_logs(data, api_name="PvUnsubscribeMcp")
            result_json = ExtCallServiceView().pv_unsubscribe_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class PvStartOrStopMcp(BaseHandler):  # 启动或停止mcp服务
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def get(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            if not verify_request_secret(data):
                self.write(RETURN_EXCEPT)
                self.finish()
            generate_logs(data, api_name="PvStartOrStopMcp")
            result_json = ExtCallServiceView().pv_start_or_stop_mcp(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


# class ImportMcpLogo(web.RequestHandler):  # 导入mcp服务logo
#     """导入WSI文件数据"""
#     interval = 1  # 任务执行的间隔时间 单位秒
#     executor = ThreadPoolExecutor(5)  # 线程池
#
#     @run_on_executor
#     def post(self):
#         self.set_header("Content-type", "application/json")
#         self.set_header('Connection', 'close')
#         self.set_header('Server', 'TornadoServer/6.1')
#         try:
#             generate_logs({}, api_name="ImportWsiFiles")  # 记录系统日志
#             token = self.request.headers["token"]
#             data = self.request.files['files'][0]
#             result_json = ServiceView().import_wsi_file(data, token)
#             self.write(result_json)
#         except Exception as e:
#             generate_logs(e, log_type="except")  # 添加系统日志
#             result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
#             self.write(result_json)

class SubscriptionTools(web.RequestHandler):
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
            generate_logs(data, api_name="SubscriptionTools")
            res_json = ServiceView().get_subscription_tools(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps(
                {"status": 202, "data": None, "message": "获取MCP调用量失败"}
            )
            self.write(res_json)
