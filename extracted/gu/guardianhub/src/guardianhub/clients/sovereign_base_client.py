# guardianhub/clients/sovereign_base_client.py
import httpx
from typing import Any, Optional
from opentelemetry import baggage, propagate, context as otel_context
from guardianhub import get_logger
from guardianhub.config.settings import settings

logger = get_logger(__name__)
from typing import Protocol

class Authenticator(Protocol):
    async def get_headers(self, tenant_id: Optional[str]) -> dict:
        ...


# Internal Service Auth (JWT/Baggage)
class InternalAuthenticator:
    async def get_headers(self, tenant_id: Optional[str]) -> dict:
        token = baggage.get_baggage("access_token")
        headers = {}
        if token:
            headers['Authorization'] = f"{token}"
        if tenant_id:
            headers['X-Tenant-ID'] = str(tenant_id)
        return headers


# External Service Auth (OpenClaw / Custom Keys)
class OpenClawAuthenticator:
    def __init__(self, api_key: str):
        self.api_key = api_key

    async def get_headers(self, openclaw_gateway_token: str) -> dict:
        # OpenClaw doesn't use JWT, it uses a custom key
        openclaw_gateway_token = settings.credentials.get("OPENCLAW_GATEWAY_TOKEN")
        return {"Authorization": f"Bearer {openclaw_gateway_token}"}

# External Service Auth (OpenClaw / Custom Keys)
class LiteLLMAuthenticator:
    def __init__(self, api_key: str):
        self.api_key = api_key

    async def get_headers(self, litellm_gateway_token: str) -> dict:
        # OpenClaw doesn't use JWT, it uses a custom key
        litellm_master_key = settings.credentials.get("LITELLM_MASTER_KEY")
        return {"Authorization": f"Bearer {litellm_master_key}"}



def _context_tenant(current_ctx) -> Optional[str]:
    """Tenant of the running code: OTel baggage, else the Temporal interceptor's X_TENANT_ID (set in activities and
    workflows, where baggage is usually absent). Without the fallback, calls made from activities carried no
    X-Tenant-ID and tenant-scoped services (vector-db) filed them under their default tenant."""
    from guardianhub.tenancy import current_tenant
    return current_tenant(baggage.get_baggage("tenant_id", current_ctx))


class SovereignBaseClient:
    """
    Refactored Base Client: Uses a shared session to prevent socket exhaustion.
    Ensures Identity, Tenant, and Trace baggage are injected into every strike.
    """

    def __init__(self, shared_client: httpx.AsyncClient, base_url: str,default_timeout: float = 30.0,authenticator: Optional[Authenticator] = None):
        self._client = shared_client  # <--- Shared from the "Well"
        self._base_url = base_url.rstrip('/')
        self._default_timeout = default_timeout
        self.authenticator = authenticator or InternalAuthenticator()
         # 🎯 The pluggable strategy

    async def _request(
            self,
            method: str,
            path: Optional[str] = None,
            token: Optional[str] = None,
            tenant_id: Optional[str] = None,
            timeout: Optional[float] = None,  # 🎯 Per-request override
            **kwargs
    ) -> Any:
        request_timeout = timeout if timeout is not None else self._default_timeout
        # A caller that passes a dict gets the response headers in it (LiteLLM's x-litellm-response-cost)
        response_headers: Optional[dict] = kwargs.pop("response_headers", None)
        if path:
            url = f"{self._base_url.rstrip('/')}/{path.lstrip('/')}"
        else:
            url = self._base_url

        current_ctx = otel_context.get_current()
        headers = kwargs.get('headers', {}).copy()

        # 1. Gather Context (The "Default" or "Fallback" identity)
        bg_tenant = tenant_id or _context_tenant(current_ctx)
        bg_token = baggage.get_baggage("access_token", current_ctx)

        if bg_token:
            token_val = bg_token if "Bearer" in str(bg_token) else f"Bearer {bg_token}"
            headers['Authorization'] = token_val

        if bg_tenant:
            headers['X-Tenant-ID'] = str(bg_tenant)
            headers['X-Sovereign-Context'] = "active"

        # 2. Strict Authenticator Override (MANDATORY TOP PRIORITY)
        # .update() forces the authenticator to overwrite Authorization, Tenant, etc.
        if self.authenticator:
            auth_headers = await self.authenticator.get_headers(tenant_id)
            if auth_headers:
                headers.update(auth_headers)

        # 3. Final Propagation
        propagate.inject(headers)
        kwargs['headers'] = headers

        try:
            # 🚀 Use the shared client (No 'async with' here!)
            response = await self._client.request(method, url,timeout=request_timeout, **kwargs)
            response.raise_for_status()
            if response_headers is not None:
                response_headers.update({k.lower(): v for k, v in response.headers.items()})
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"❌ [SOVEREIGN_FAILURE] {method} {path} | Status: {e.response.status_code}")
            raise

    def _build_headers(self, tenant_id: Optional[str] = None, extra_headers: Optional[dict] = None) -> dict:
        current_ctx = otel_context.get_current()
        headers = (extra_headers or {}).copy()
        bg_tenant = tenant_id or _context_tenant(current_ctx)
        bg_token = baggage.get_baggage("access_token", current_ctx)
        if bg_token:
            headers['Authorization'] = bg_token if "Bearer" in str(bg_token) else f"Bearer {bg_token}"
        if bg_tenant:
            headers['X-Tenant-ID'] = str(bg_tenant)
            headers['X-Sovereign-Context'] = "active"
        propagate.inject(headers)
        return headers

    async def _raw_request(
            self,
            method: str,
            path: Optional[str] = None,
            tenant_id: Optional[str] = None,
            timeout: Optional[float] = None,
            **kwargs,
    ) -> httpx.Response:
        request_timeout = timeout if timeout is not None else self._default_timeout
        url = f"{self._base_url}/{path.lstrip('/')}" if path else self._base_url
        headers = self._build_headers(tenant_id=tenant_id, extra_headers=kwargs.get("headers"))
        if self.authenticator:
            auth_headers = await self.authenticator.get_headers(tenant_id)
            if auth_headers:
                headers.update(auth_headers)
        kwargs["headers"] = headers
        return await self._client.request(method, url, timeout=request_timeout, **kwargs)