import json
from tornado import web
from concurrent.futures import ThreadPoolExecutor
from tornado.concurrent import run_on_executor

from project_services.msg_module.msg_views import MessageViews
from project_services.users_module.users_public import check_permission
from project_services.system_config_module.os_logs import generate_logs


class MsgNums(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def get(self):
        self.set_header("Content-type", "application/json")
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            # generate_logs(data, api_name="MsgNums")
            result_json = MessageViews().msg_nums(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class MsgList(web.RequestHandler):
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
            generate_logs(data, api_name="MsgList")
            result_json = MessageViews().msg_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class ReadAllMsg(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def get(self):
        self.set_header("Content-type", "application/json")
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="ReadAllMsg")
            result_json = MessageViews().read_all_msg(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class ReadMsg(web.RequestHandler):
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
            generate_logs(data, api_name="ReadMsg")
            result_json = MessageViews().read_msg(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class DeleteMsg(web.RequestHandler):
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
            generate_logs(data, api_name="DeleteMsg")
            result_json = MessageViews().delete_msg(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class DeleteAllMsg(web.RequestHandler):
    interval = 1
    executor = ThreadPoolExecutor(10)

    def prepare(self):
        permission = check_permission(self.request)
        if not permission[0]:
            self.write(json.dumps({"status": 209, "message": permission[1]}))
            self.finish()

    @run_on_executor
    def get(self):
        self.set_header("Content-type", "application/json")
        self.set_header('Connection', 'close')
        self.set_header('Server', 'TornadoServer/6.4')
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="DeleteAllMsg")
            result_json = MessageViews().delete_all_msg(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)
