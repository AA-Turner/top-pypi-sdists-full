"""Webhook authentication helpers shared by published channel builtins.

Kept private so a channel implementation can validate a request without
importing ``rasa.core.channels``.
"""

from __future__ import annotations

import hmac
import logging
from base64 import b64encode
from functools import wraps
from typing import Any, Callable, Dict, Optional, Text

import jwt
from sanic.exceptions import Unauthorized
from sanic.request import Request

from rasa.core.constants import BEARER_TOKEN_PREFIX

logger = logging.getLogger(__name__)

BASIC_AUTH_SCHEME = "Basic"


def decode_jwt(bearer_token: Text, jwt_key: Text, jwt_algorithm: Text) -> Dict:
    """Decodes a Bearer Token using the specific JWT key and algorithm."""
    authorization_header_value = bearer_token.replace(BEARER_TOKEN_PREFIX, "")
    return jwt.decode(authorization_header_value, jwt_key, algorithms=[jwt_algorithm])


def decode_bearer_token(
    bearer_token: Text, jwt_key: Text, jwt_algorithm: Text
) -> Optional[Dict]:
    """Decodes a Bearer Token using the specific JWT key and algorithm."""
    try:
        return decode_jwt(bearer_token, jwt_key, jwt_algorithm)
    except jwt.exceptions.InvalidSignatureError:
        logger.error("JWT public key invalid.")
    except Exception:
        logger.exception("Failed to decode bearer token.")

    return None


def create_auth_requested_response_provider(
    realm: str,
) -> Callable[[Request, Any, Any], "ResponseWithAuthRequested"]:
    def _provider(
        request: Request, *args: Any, **kwargs: Any
    ) -> ResponseWithAuthRequested:
        return ResponseWithAuthRequested(scheme=BASIC_AUTH_SCHEME, realm=realm)

    return _provider


class ResponseWithAuthRequested(Unauthorized):
    """Custom exception to request authentication."""

    def __init__(self, scheme: str, realm: str) -> None:
        super().__init__(
            message="Authentication requested.", scheme=scheme, realm=realm
        )


def requires_basic_auth(
    username: Optional[Text],
    password: Optional[Text],
    auth_request_provider: Optional[Callable[[Request, Any, Any], Unauthorized]] = None,
) -> Callable:
    """Decorator to require basic auth for a route."""

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(request: Request, *args: Any, **kwargs: Any) -> Any:
            if not username or not password:
                return await func(request, *args, **kwargs)

            auth_header = request.headers.get("Authorization")

            if not auth_header and auth_request_provider:
                exception = auth_request_provider(request, *args, **kwargs)
                logger.debug(
                    f"Responding with {exception.status_code} and "
                    f"necessary auth headers {exception.headers}"
                )
                raise exception

            if not auth_header or not auth_header.startswith("Basic "):
                logger.error("Missing or invalid authorization header.")
                raise Unauthorized("Missing or invalid authorization header.")

            encoded = b64encode(f"{username}:{password}".encode()).decode()
            username_password_digest: str = auth_header[len(BASIC_AUTH_SCHEME) :]
            username_password_digest = username_password_digest.strip()

            if not hmac.compare_digest(username_password_digest, encoded):
                logger.error("Invalid username or password.")
                raise Unauthorized("Invalid username or password.")

            return await func(request, *args, **kwargs)

        return wrapper

    return decorator
