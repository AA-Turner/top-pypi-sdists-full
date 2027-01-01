"""Reports a mission's gate or plan status to Sutram."""
from typing import Any, Dict

import httpx

from guardianhub import get_logger

logger = get_logger(__name__)


async def sync_plan_state(callback_url: str, tenant_id: str, callback_payload: Dict[str, Any]) -> bool:
    """An error answer from Sutram is logged, not raised; one that cannot be reached raises, so the activity retries."""
    if not callback_url:
        logger.info("[PROPOSAL_SYNC] No callback url: nothing sent")
        return True
    from guardianhub.agents.auth import caller_auth_headers
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(30.0, connect=10.0)) as client:
            response = await client.post(callback_url, json=callback_payload,
                                         headers={"X-Tenant-ID": str(tenant_id), **caller_auth_headers()})
            response.raise_for_status()
        logger.info("📞 [PROPOSAL_SYNC] Sutram has the new status")
    except httpx.HTTPStatusError as e:
        logger.warning(f"⚠️ [PROPOSAL_SYNC] Sutram answered {e.response.status_code}; the mission goes on")
    return True
