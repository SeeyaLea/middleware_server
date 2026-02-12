"""
author:jiaodc
version:2026-0212
"""

from concurrent.futures import ThreadPoolExecutor
import json
from tornado import web
from tornado.concurrent import run_on_executor

from project_services.views.ext_call_service_view import ExtCallServiceView
from project_services.utils.public_tools import (
    verify_request_secret,
    RETURN_EXCEPT,
)
from project_services.services.os_logs import generate_logs
from project_services.utils.public_tools import (
    RE_FAILED,
    result_json,
    RE_SUCCESS,
)


class PvManageGetMcpList(web.RequestHandler):  # 管理端 应用商店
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
            generate_logs(data, api_name="PvManageGetMcpList")
            result_json = ExtCallServiceView().get_manage_mcp_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class PvUserGetMcpList(web.RequestHandler):  # 用户端 应用商店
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
            result_json = ExtCallServiceView().get_manage_mcp_list(data)  # 用户端
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class UserGetModuleList(web.RequestHandler):  # pv 用户端 模型列表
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


class PvSubscribeMcp(web.RequestHandler):  # mcp订阅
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
            generate_logs(data, api_name="PvSubscribeMcp")
            result_json = ExtCallServiceView().pv_subscribe_mcp(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class PvUnsubscribeMcp(web.RequestHandler):  # 取消mcp订阅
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
            generate_logs(data, api_name="PvUnsubscribeMcp")
            result_json = ExtCallServiceView().pv_unsubscribe_mcp(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class PvStartOrStopMcp(web.RequestHandler):  # 启动或停止mcp服务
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
            generate_logs(data, api_name="PvStartOrStopMcp")
            result_json = ExtCallServiceView().pv_start_or_stop_mcp(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)
