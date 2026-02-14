import os
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import config

try:
    import jwt
    from jwt import (
        DecodeError,
        ExpiredSignatureError,
        ImmatureSignatureError,
        InvalidAudienceError,
        InvalidIssuerError,
        InvalidSignatureError,
    )
except ImportError:  # pragma: no cover
    jwt = None

    class DecodeError(Exception):
        pass

    class ExpiredSignatureError(Exception):
        pass

    class ImmatureSignatureError(Exception):
        pass

    class InvalidAudienceError(Exception):
        pass

    class InvalidIssuerError(Exception):
        pass

    class InvalidSignatureError(Exception):
        pass


class TokenValidationError(Exception):
    """Token 校验失败。"""


@dataclass
class AuthIdentity:
    user: dict[str, Any]
    org: dict[str, Any]


class JwtTokenProvider:
    """
    Token 技术实现层（JWT）。

    仅负责：
    - JWT 解码
    - 签名校验
    - 过期校验
    - issuer/audience 校验
    """

    def __init__(
        self,
        secret: str | None,
        algorithm: str = "HS256",
        issuer: str | None = None,
        audience: str | None = None,
    ):
        self._secret = secret
        self._algorithm = algorithm
        self._issuer = issuer
        self._audience = audience

    def validate_token(self, token: str) -> AuthIdentity:
        payload = self._decode_jwt(token)
        return AuthIdentity(
            user=self._build_user(payload),
            org=self._build_org(payload),
        )

    def _decode_jwt(self, token: str) -> dict[str, Any]:
        if not token:
            raise TokenValidationError("empty token")

        if jwt is None:
            raise TokenValidationError("jwt backend unavailable")

        if not self._secret:
            raise TokenValidationError("jwt secret not configured")

        decode_kwargs: dict[str, Any] = {}
        if self._issuer:
            decode_kwargs["issuer"] = self._issuer
        if self._audience:
            decode_kwargs["audience"] = self._audience

        try:
            return jwt.decode(
                token,
                key=self._secret,
                algorithms=[self._algorithm],
                **decode_kwargs,
            )
        except ExpiredSignatureError as error:
            raise TokenValidationError("token expired") from error
        except ImmatureSignatureError as error:
            raise TokenValidationError("token not active yet") from error
        except InvalidSignatureError as error:
            raise TokenValidationError("invalid token signature") from error
        except InvalidIssuerError as error:
            raise TokenValidationError("invalid token issuer") from error
        except InvalidAudienceError as error:
            raise TokenValidationError("invalid token audience") from error
        except DecodeError as error:
            raise TokenValidationError("token decode failed") from error
        except Exception as error:
            raise TokenValidationError("token validate failed") from error

    @staticmethod
    def _build_user(payload: dict[str, Any]) -> dict[str, Any]:
        user_id = payload.get("user_id") or payload.get("sub")
        if not user_id:
            raise TokenValidationError("missing user id in token")

        user: dict[str, Any] = {
            "user_id": str(user_id),
            "user_name": payload.get("user_name"),
            "user_email": payload.get("user_email"),
        }

        role_info = payload.get("role_info")
        if role_info is not None:
            user["role_info"] = role_info
        return user

    @staticmethod
    def _build_org(payload: dict[str, Any]) -> dict[str, Any]:
        if isinstance(payload.get("org"), dict):
            return payload["org"]

        org_id = payload.get("org_id")
        org_name = payload.get("org_name")
        return {
            "org_id": str(org_id) if org_id is not None else "",
            "org_name": org_name or "",
        }


@lru_cache(maxsize=1)
def get_token_provider() -> JwtTokenProvider:
    secret = os.getenv("AUTH_JWT_SECRET") or getattr(config, "AUTH_JWT_SECRET", None) or getattr(config, "API_SECRET", None)
    algorithm = os.getenv("AUTH_JWT_ALGORITHM") or getattr(config, "AUTH_JWT_ALGORITHM", "HS256")
    issuer = os.getenv("AUTH_JWT_ISSUER") or getattr(config, "AUTH_JWT_ISSUER", None)
    audience = os.getenv("AUTH_JWT_AUDIENCE") or getattr(config, "AUTH_JWT_AUDIENCE", None)
    return JwtTokenProvider(
        secret=secret,
        algorithm=algorithm,
        issuer=issuer,
        audience=audience,
    )
