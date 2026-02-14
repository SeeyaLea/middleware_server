import json
from typing import Optional, Awaitable, Any
from concurrent.futures import ThreadPoolExecutor
from tornado import web
from pydantic import ValidationError

from app.common import LogSprint
from app.infra.auth.token_provider import get_token_provider, TokenValidationError
from app.infra.auth.token_blacklist_store import get_token_blacklist_store

DEFAULT_INTERVAL_SECONDS = 1
DEFAULT_MAX_WORKERS = 10


class BaseHandler(web.RequestHandler):
    """基础 Handler：身份校验与请求上下文注入。"""

    AUTH_REQUIRED = True
    interval = DEFAULT_INTERVAL_SECONDS
    executor = ThreadPoolExecutor(DEFAULT_MAX_WORKERS)

    def initialize(self, token_provider=None, blacklist_store=None):
        """允许通过路由注入认证/黑名单组件，便于替换与测试。"""
        self._token_provider = token_provider or get_token_provider()
        self._token_blacklist_store = blacklist_store or get_token_blacklist_store()

    def data_received(self, chunk: bytes) -> Optional[Awaitable[None]]:
        pass

    def prepare(self):
        """身份鉴权"""
        if not self.AUTH_REQUIRED:
            return

        token = self._extract_token_from_headers()
        if not token:
            self._write_auth_error("missing token")

        if self._token_blacklist_store and self._token_blacklist_store.is_blacklisted(token):
            self._write_auth_error("token revoked")

        try:
            auth_identity = self._token_provider.validate_token(token)
        except TokenValidationError as error:
            LogSprint.warning("token validation failed: %s", str(error))
            self._write_auth_error("invalid token")

        current_user, current_org = self._extract_identity(auth_identity)
        self._set_request_context(
            current_user=current_user,
            current_org=current_org,
        )

    def _set_common_headers(self):
        self.set_header("Content-type", "application/json")
        self.set_header("Connection", "close")
        self.set_header("Server", "TornadoServer/6.4")

    def _request_context(self) -> dict[str, Any]:
        if not hasattr(self.request, "context") or self.request.context is None:
            self.request.context = {}
        return self.request.context

    def _set_request_context(self, current_user: dict[str, Any], current_org: dict[str, Any]):
        context = self._request_context()
        context["current_user"] = current_user
        context["current_org"] = current_org

    @staticmethod
    def _extract_identity(auth_identity: Any) -> tuple[dict[str, Any], dict[str, Any]]:
        """
        兼容 token_provider 返回 dataclass 或 dict。
        这里不做 token 细节解析，解析由 token_provider 负责。
        """
        if hasattr(auth_identity, "user"):
            current_user = getattr(auth_identity, "user") or {}
            current_org = getattr(auth_identity, "org") or {}
            return current_user, current_org

        if isinstance(auth_identity, dict):
            current_user = auth_identity.get("user") or {}
            current_org = auth_identity.get("org") or {}
            return current_user, current_org

        raise TokenValidationError("invalid auth identity result")

    def get_current_user(self):
        return self._request_context().get("current_user")

    @property
    def current_org(self):
        return self._request_context().get("current_org")

    def _extract_token_from_headers(self) -> Optional[str]:
        auth_header = self.request.headers.get("Authorization", "").strip()
        if auth_header.lower().startswith("bearer "):
            token = auth_header[7:].strip()
            return token if token else None

        token = self.request.headers.get("token", "").strip()
        return token if token else None

    def _write_auth_error(self, message: str):
        self.set_status(401)
        self.finish({"code": 401, "message": message})
        raise web.Finish()

    def _validate_body(self, model_class):
        """验证请求参数"""
        try:
            return model_class(**json.loads(self.request.body)), None
        except ValidationError as validation_error:
            LogSprint.error("参数验证失败: %s", validation_error.errors())
            return None, validation_error.errors()
