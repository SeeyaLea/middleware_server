"""
author:WuZhengJin
date:2025/11/19
"""
import json
from tornado import web
from concurrent.futures import ThreadPoolExecutor
from tornado.concurrent import run_on_executor

from project_services.system_config_module.system_config_view import ConsoleStatistics
from project_services.users_module.users_public import check_permission
from project_services.system_config_module.os_logs import generate_logs


class ServersStatistics(web.RequestHandler):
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
        self.set_header('Server', 'TornadoServer/6.1')
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="ServersStatistics")
            res_json = ConsoleStatistics().servers_statistics(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps({"status": 202, "data": None, "message": "获取服务各状态统计失败"})
            self.write(res_json)



class ServerPageView(web.RequestHandler):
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
        self.set_header('Server', 'TornadoServer/6.1')
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="ServerPageView")
            res_json = ConsoleStatistics().server_page_view(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps({"status": 202, "data": None, "message": "获取MCP服务访问量趋势失败"})
            self.write(res_json)


class ServerStatusStatistics(web.RequestHandler):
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
        self.set_header('Server', 'TornadoServer/6.1')
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="ServerStatusStatistics")
            res_json = ConsoleStatistics().server_status_statistics(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps({"status": 202, "data": None, "message": "获取服务状态统计失败"})
            self.write(res_json)


class ApiResponseTime(web.RequestHandler):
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
        self.set_header('Server', 'TornadoServer/6.1')
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="ApiResponseTime")
            res_json = ConsoleStatistics().api_response_time(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps({"status": 202, "data": None, "message": "获取API响应时间分布失败"})
            self.write(res_json)


class McpInvokeStatistics(web.RequestHandler):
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
        self.set_header('Server', 'TornadoServer/6.1')
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="McpInvokeStatistics")
            res_json = ConsoleStatistics().mcp_invoke_statistics(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps({"status": 202, "data": None, "message": "获取MCP调用情况失败"})
            self.write(res_json)


class McpSubscriptionNum(web.RequestHandler):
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
        self.set_header('Server', 'TornadoServer/6.1')
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="McpSubscriptionNum")
            res_json = ConsoleStatistics().mcp_subscription_num(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps({"status": 202, "data": None, "message": "获取MCP订阅量失败"})
            self.write(res_json)


class McpInvokeNum(web.RequestHandler):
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
        self.set_header('Server', 'TornadoServer/6.1')
        try:
            data = json.loads(self.request.body)
            generate_logs(data, api_name="McpInvokeNum")
            res_json = ConsoleStatistics().mcp_invoke_num(data)
            self.write(res_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            res_json = json.dumps({"status": 202, "data": None, "message": "获取MCP调用量失败"})
            self.write(res_json)