# In sutram_services/llm/llm_client.py
import json
from typing import Dict, Any, Optional, Type, TypeVar

from guardianhub import get_logger
from guardianhub.clients.sovereign_base_client import SovereignBaseClient,OpenClawAuthenticator
from guardianhub.utils.json_utils import parse_structured_response, extract_json_from_text
from guardianhub.clients.llm_worker import LLMWorker
from pydantic import BaseModel
from guardianhub.config.settings import settings

logger = get_logger(__name__)
T = TypeVar('T', bound=BaseModel)
import httpx

class OpenclawClient(SovereignBaseClient):
    """Service for managing LLM interactions."""

    def __init__(self, shared_client: httpx.AsyncClient) -> None:
        """Initialize with the shared pool from the ServiceContainer."""
        # 1. Standardize on settings endpoints
        super().__init__(
            shared_client=shared_client,
            base_url=settings.endpoints.get("OPENCLAW_GATEWAY_URL"),
            authenticator=OpenClawAuthenticator(settings.credentials.get("OPENCLAW_GATEWAY_TOKEN"))
        )

    # ============================================================================
    # REFACTORED STRIKE METHODS
    # ============================================================================

    async def execute(self, payload: Dict[str, Any]) -> bool:
        """Call a tool on the shared OpenClaw. Refused for a tenant that has its own (openclaw_gateways)."""
        from guardianhub.clients.openclaw_gateways import GatewayUnknown, gateway_for
        gateway = await gateway_for()
        if gateway.tenant:
            raise GatewayUnknown(f"tenant '{gateway.tenant}' has its own OpenClaw: use GatewayInterrogatorSpark")
        # _request handles Tenant-ID, Authorization, and OTel Tracing automatically
        response = await self._request(
            method="POST",
            path="/tools/invoke",
            json=payload
        )
        return response
