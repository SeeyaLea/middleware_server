import os
from dataclasses import dataclass
from hashlib import sha256

import config

from app.infra.cache.redis_connector import redis_connection_method


class NoopTokenBlacklistStore:
    """默认黑名单实现：不做任何拦截。"""

    def is_blacklisted(self, _token: str) -> bool:
        return False

    def revoke(self, _token: str, _ttl_seconds: int | None = None):
        return None


@dataclass
class RedisTokenBlacklistStore:
    """Redis 黑名单存取层，不承载业务决策。"""

    key_prefix: str = "auth:blacklist:"

    def _key(self, token: str) -> str:
        token_hash = sha256(token.encode("utf-8")).hexdigest()
        return f"{self.key_prefix}{token_hash}"

    def is_blacklisted(self, token: str) -> bool:
        redis_conn = redis_connection_method()
        if redis_conn is None:
            return False
        key = self._key(token)
        return bool(redis_conn.exists(key))

    def revoke(self, token: str, ttl_seconds: int | None = None):
        redis_conn = redis_connection_method()
        if redis_conn is None:
            return

        key = self._key(token)
        if ttl_seconds and ttl_seconds > 0:
            redis_conn.setex(key, ttl_seconds, "1")
            return
        redis_conn.set(key, "1")


def get_token_blacklist_store():
    enabled = os.getenv("AUTH_ENABLE_TOKEN_BLACKLIST")
    if enabled is None:
        enabled = str(getattr(config, "AUTH_ENABLE_TOKEN_BLACKLIST", "0"))

    if str(enabled).lower() in {"1", "true", "yes", "on"}:
        return RedisTokenBlacklistStore()
    return NoopTokenBlacklistStore()
