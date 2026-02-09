import json
from tornado import web
from concurrent.futures import ThreadPoolExecutor
from tornado.concurrent import run_on_executor

from project_services.views.apikey_views import ApikeyViews
from project_services.services.user_service import check_permission
from project_services.services.os_logs import generate_logs


class ApikeyList(web.RequestHandler):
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
            generate_logs(data, api_name="ApikeyList")
            result_json = ApikeyViews().apikey_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class CreateApikey(web.RequestHandler):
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
            generate_logs(data, api_name="CreateApikey")
            result_json = ApikeyViews().create_apikey(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class UpdateApikeyRate(web.RequestHandler):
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
            generate_logs(data, api_name="UpdateApikeyRate")
            result_json = ApikeyViews().update_apikey_rate(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class DeleteApikey(web.RequestHandler):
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
            generate_logs(data, api_name="DeleteApikey")
            result_json = ApikeyViews().delete_apikey(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class GetApikeyUsage(web.RequestHandler):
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
            generate_logs(data, api_name="GetApikeyUsage")
            result_json = ApikeyViews().get_apikey_usage(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class ApikeyAuth(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="ApikeyAuth")
            result_json = ApikeyViews().apikey_auth(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class ApiCallLogCallback(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="ApiCallLogCallback")
            result_json = ApikeyViews().api_call_log_callback(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)
