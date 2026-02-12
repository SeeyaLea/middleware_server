"""
author: UnPuzzle Module
date: 2025/11/19
UnPuzzle 模型部署 API
"""

from tornado import web
from concurrent.futures import ThreadPoolExecutor
import json
from tornado.concurrent import run_on_executor

from project_services.views.unpuzzle_view import UnPuzzleView
from project_services.services.os_logs import generate_logs
from project_services.services.user_service import check_permission


class DeployUnPuzzleModel(web.RequestHandler):
    """
    部署 UnPuzzle 模型 API

    请求参数：
        - server_name: 服务名称
        - server_desc: 服务描述
        - visibility: 可见性
        - server_tag: 服务标签
        - logo_img: logo图片
        - server_version: 服务版本
        - onnx_path: ONNX模型路径
        - data_type: 数据类型
        - task_type: 任务类型

    注意: model_config_path 根据 onnx_path 自动构建
          例如: /data/as0101/checkpoints/best.onnx -> /data/as0101/model_config.yaml
    """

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
            generate_logs(data, api_name="DeployUnPuzzleModel")
            result_json = UnPuzzleView().deploy_unpuzzle_model(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class UnPuzzleDeployCallback(web.RequestHandler):
    """
    UnPuzzle 部署回调接口

    接收 UnPuzzle 注册服务端部署成功后的回调通知

    请求参数：
        - server_id (str): 服务ID
        - success (bool): 是否部署成功
        - message (str): 回调消息
        - server_url (str): 部署后的服务URL
        - credential_type (str): 凭证类型
        - secret_encrypted (str): 加密凭证
    """

    interval = 1
    executor = ThreadPoolExecutor(10)

    @run_on_executor
    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="UnPuzzleDeployCallback")
            result_json = UnPuzzleView().handle_deploy_callback(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class LoadUnPuzzleModel(web.RequestHandler):
    """
    加载 UnPuzzle 模型接口

    通过 service_id 查询 service_url，向 UnPuzzle 服务端发送加载模型请求

    请求参数：
        - service_id (int): 服务ID
    """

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
            generate_logs(data, api_name="LoadUnPuzzleModel")
            result_json = UnPuzzleView().load_model(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class UnloadUnPuzzleModel(web.RequestHandler):
    """
    卸载 UnPuzzle 模型接口

    通过 service_id 查询 service_url，向 UnPuzzle 服务端发送卸载模型请求

    请求参数：
        - service_id (int): 服务ID
    """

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
            generate_logs(data, api_name="UnloadUnPuzzleModel")
            result_json = UnPuzzleView().unload_model(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)


class UpdateModelStatus(web.RequestHandler):
    """
    更新 UnPuzzle 模型状态接口

    请求参数：
        - service_id (int): 服务ID
        - model_status (str): 模型状态
    """

    interval = 1
    executor = ThreadPoolExecutor(10)

    def post(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")
        try:
            data = json.loads(self.request.body)  # 获得请求参数
            generate_logs(data, api_name="UpdateModelStatus")
            result_json = UnPuzzleView().update_model_status(data)
            self.write(result_json)
        except Exception as e:
            generate_logs(e, log_type="except")  # 添加系统日志
            result_json = json.dumps(
                {"status": 202, "data": None, "message": "请求异常,稍后再试!"}
            )
            self.write(result_json)
