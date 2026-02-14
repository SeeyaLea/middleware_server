
from tornado.concurrent import run_on_executor
from app.handlers.base_handler import BaseHandler


class AddService(BaseHandler):
    """添加服务"""
    @run_on_executor
    def post(self):
        self._set_common_headers()

        # TODO: 调用facade 添加服务


class DeleteService(BaseHandler):
    """删除服务"""

    @run_on_executor
    def post(self):
        self._set_common_headers()

        # TODO: 调用facade 删除服务