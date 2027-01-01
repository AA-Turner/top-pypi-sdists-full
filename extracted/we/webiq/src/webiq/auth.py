"""Authentication providers for Web IQ SDK."""

import asyncio
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

#: Default OAuth scope for the Web IQ API.
DEFAULT_SCOPE = "https://api.microsoft.ai/.default"


class AuthProvider(ABC):
    """Base class for authentication providers."""

    @abstractmethod
    def get_headers(self) -> Dict[str, str]:
        """Return headers required for authentication."""

    async def get_headers_async(self) -> Dict[str, str]:
        """Async variant of :meth:`get_headers`."""
        return await asyncio.to_thread(self.get_headers)


class ApiKeyAuth(AuthProvider):
    """API key authentication via the ``x-apikey`` header."""

    def __init__(self, api_key: str):
        trimmed = api_key.strip() if isinstance(api_key, str) else ""
        if not trimmed:
            raise ValueError("api_key must be a non-empty string")
        self.api_key = trimmed

    def get_headers(self) -> Dict[str, str]:
        return {"x-apikey": self.api_key}


class EntraIDAuth(AuthProvider):
    """Bearer-token authentication via an ``azure-identity`` ``TokenCredential``."""

    def __init__(self, credential: Any, *, scope: Optional[str] = None):
        if credential is None:
            raise ValueError("credential must be a TokenCredential instance")
        effective_scope = scope if scope is not None else DEFAULT_SCOPE
        if not isinstance(effective_scope, str) or not effective_scope.strip():
            raise ValueError("scope must be a non-empty string")
        self._credential = credential
        self._scope = effective_scope

    def get_headers(self) -> Dict[str, str]:
        token = self._credential.get_token(self._scope)
        return {"Authorization": f"Bearer {token.token}"}

    async def get_headers_async(self) -> Dict[str, str]:
        get_token = getattr(self._credential, "get_token", None)
        if asyncio.iscoroutinefunction(get_token):
            token = await get_token(self._scope)
            return {"Authorization": f"Bearer {token.token}"}
        return await asyncio.to_thread(self.get_headers)


def create_auth(
    *,
    api_key: Optional[str] = None,
    credential: Optional[Any] = None,
    scope: Optional[str] = None,
) -> AuthProvider:
    """Create an :class:`AuthProvider` from an API key or a ``TokenCredential``."""
    if credential is not None:
        return EntraIDAuth(credential, scope=scope)
    if api_key is not None:
        return ApiKeyAuth(api_key)
    raise ValueError("Either api_key or credential must be provided")
