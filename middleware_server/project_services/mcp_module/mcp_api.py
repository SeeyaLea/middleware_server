"""
author:jiaodc
date:2025/11/19
"""

from tornado import web
from concurrent.futures import ThreadPoolExecutor
import json
from tornado.concurrent import run_on_executor

from project_services.mcp_module.mcp_view import MCP_View, ExtCallMcpView
from project_services.public_module.public_tools import verify_request_secret, RETURN_EXCEPT
from project_services.system_config_module.os_logs import generate_logs
from project_services.users_module.users_public import check_permission


class AddMcpService(web.RequestHandler):  # 添加mcp 服务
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="AddMcpService")
            result_json = MCP_View().add_mcp_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class DeleteMcpService(web.RequestHandler):  # 删除mcp 服务
    nterval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="DeleteMcpService")
            result_json = MCP_View().delete_mcp_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class UpdateMcpService(web.RequestHandler):  # 更新mcp 服务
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="UpdateMcpService")
            result_json = MCP_View().update_mcp_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class GetMcpServiceList(web.RequestHandler):  # 获取mcp 服务列表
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="GetMcpServiceList")
            result_json = MCP_View().get_mcp_service_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class GetMcpServiceDetail(web.RequestHandler):  # 获取mcp 服务详情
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="GetMcpServiceDetail")
            result_json = MCP_View().get_mcp_service_detail(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class  PingMcpServiceTest(web.RequestHandler):  # mcp服务联通测试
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="PingMcpServiceTest")
            result_json = MCP_View().ping_mcp_service_test(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class StartOrStopMcpService(web.RequestHandler):  # MCP服务启停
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="StartOrStopMcpService")
            result_json = MCP_View().start_or_stop_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class MaintenanceMcpService(web.RequestHandler):  # MCP服务维护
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="MaintenanceMcpService")
            result_json = MCP_View().start_or_stop_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class ApprovalMcpService(web.RequestHandler):  # MCP服务审核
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="ApprovalMcpService")
            result_json = MCP_View().approval_mcp_service(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class SubscribeMcpService(web.RequestHandler):  # 订阅mcp 服务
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="SubscribeMcpService")
            result_json = MCP_View().user_subscribe_mcp(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class UnSubscribeMcpService(web.RequestHandler):  # 取消订阅mcp 服务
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="UnSubscribeMcpService")
            result_json = MCP_View().user_cancel_subscribe_mcp(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class McpServiceMarketList(web.RequestHandler):  # 订阅mcp 服务列表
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="McpServiceMarketList")
            result_json = MCP_View().service_market_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


# 我的订阅 ：列表、
class MySubscribeMcpList(web.RequestHandler):  # 订阅mcp 服务列表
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="MySubscribeMcpList")
            result_json = MCP_View().my_subscribe_mcp_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class GetMcpToolsList(web.RequestHandler):  # mcp 工具列表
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="GetMcpToolsList")
            result_json = MCP_View().get_tool_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


# 添加标签
class AddMcpTags(web.RequestHandler):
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="AddMcpTags")
            result_json = MCP_View().add_mcp_tag(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class DeleteMcpTags(web.RequestHandler):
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
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="DeleteMcpTags")
            result_json = MCP_View().delete_mcp_tag(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class GetMcpTagsList(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            # self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.write({"status": 209, 'message': permission[1]})
            self.finish()

    @run_on_executor
    def get(self):
        self.set_header("Content-type", "application/json")
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="GetMcpTagsList")
            result_json = MCP_View().get_tag_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class PvUserGetMcpList(web.RequestHandler):  # pv 用户端获取mcp列表
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            if not verify_request_secret(data):
                self.write(RETURN_EXCEPT)
                self.finish()
            generate_logs(data, api_name="PvUserGetMcpList")
            result_json = ExtCallMcpView().get_subscribe_mcp_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class GetPublicMcpList(web.RequestHandler):  # 公开mcp的列表
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            if not verify_request_secret(data):
                self.write(RETURN_EXCEPT)
                self.finish()
            generate_logs(data, api_name="GetPublicMcpList")
            result_json = ExtCallMcpView().get_public_mcp_list2(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class PvSubscribeMcp(web.RequestHandler):  # mcp订阅
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def get(self):
        self.set_header("Content-type", "application/json")
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            if not verify_request_secret(data):
                self.write(RETURN_EXCEPT)
                self.finish()
            generate_logs(data, api_name="PvSubscribeMcp")
            result_json = ExtCallMcpView().pv_subscribe_mcp(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class PvUnsubscribeMcp(web.RequestHandler):  # 取消mcp订阅
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def get(self):
        self.set_header("Content-type", "application/json")
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            if not verify_request_secret(data):
                self.write(RETURN_EXCEPT)
                self.finish()
            generate_logs(data, api_name="PvUnsubscribeMcp")
            result_json = ExtCallMcpView().pv_unsubscribe_mcp(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class PvStartOrStopMcp(web.RequestHandler):  # 启动或停止mcp服务
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def get(self):
        self.set_header("Content-type", "application/json")
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            if not verify_request_secret(data):
                self.write(RETURN_EXCEPT)
                self.finish()
            generate_logs(data, api_name="PvStartOrStopMcp")
            result_json = ExtCallMcpView().pv_start_or_stop_mcp(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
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
#             result_json = MCP_View().import_wsi_file(data, token)
#             self.write(result_json)
#         except Exception as e:
#             generate_logs(e, log_type="except")  # 添加系统日志
#             result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
#             self.write(result_json)


