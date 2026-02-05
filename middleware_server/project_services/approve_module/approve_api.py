#!/usr/bin python
# -*- coding:utf-8-*-
import json
from tornado import web
from concurrent.futures import ThreadPoolExecutor
from tornado.concurrent import run_on_executor

from project_services.approve_module.approve_views import ApproveViews
from project_services.users_module.users_public import check_permission
from project_services.system_config_module.os_logs import generate_logs


class GetOrgConfig(web.RequestHandler):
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
            generate_logs(data, api_name="GetOrgConfig")
            result_json = ApproveViews().get_org_config(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class UdpateOrgConfig(web.RequestHandler):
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
            generate_logs(data, api_name="UdpateOrgConfig")
            result_json = ApproveViews().udpate_org_config(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class ApproveList(web.RequestHandler):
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
            generate_logs(data, api_name="ApproveList")
            result_json = ApproveViews().approve_list(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)


class UpdateApprove(web.RequestHandler):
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
            generate_logs(data, api_name="UpdateApprove")
            result_json = ApproveViews().update_approve(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")
            result_json = json.dumps({"status": 202, "data": None, "message": "请求异常,稍后再试!"})
            self.write(result_json)
