"""
Live AgentState rehydration for ACTIVITIES (never import from workflow code: it does network I/O).

Activities pull the current mission state from Sutram at execution time
(GET {SUTRAM_BASE_URL}/api/v1/mission/{session_id}/state, X-Tenant-ID header) instead of carrying it
through workflow payloads. Restored after it was dropped from agents/workflows/utils.py, which aiops
and lead-generation still import (`from guardianhub.agents.workflows.utils import get_live_agent_state`).
"""
import asyncio
from typing import Any, Dict

import httpx

from guardianhub import get_logger
from guardianhub.config.settings import settings

logger = get_logger(__name__)


async def fetch_live_agent_state(
    session_id: str,
    tenant_id: str,
    max_retries: int = 3,
    timeout_sec: float = 30.0
) -> Dict[str, Any]:
    """
    Rehydrates live AgentState dictionary from Sutram host service.
    Features increased timeouts and retries for checkpointer DB latency spikes.
    """
    sutram_url = settings.endpoints.get("SUTRAM_BASE_URL",
                                        "http://sutram-ai-host-service.yantram-core.svc.cluster.local:8001")
    url = f"{sutram_url}/api/v1/mission/{session_id}/state"
    from guardianhub.agents.auth import caller_auth_headers
    headers = {"X-Tenant-ID": tenant_id, **caller_auth_headers()}


    timeout_config = httpx.Timeout(timeout_sec, connect=5.0)

    for attempt in range(1, max_retries + 1):
        try:
            async with httpx.AsyncClient(timeout=timeout_config) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                state = response.json()
                logger.info(f"✅ [STATE_HYDRATED] Rehydrated state dict for Session [{session_id}]")
                return state

        except (httpx.ReadTimeout, httpx.ConnectTimeout) as timeout_err:
            if attempt < max_retries:
                backoff = attempt * 2.0
                logger.warning(
                    f"⚠️ [STATE_HYDRATION_TIMEOUT] Read timeout for [{session_id}] on attempt {attempt}/{max_retries}. "
                    f"Retrying in {backoff}s..."
                )
                await asyncio.sleep(backoff)
            else:
                logger.error(f"💥 [STATE_HYDRATION_TIMEOUT_EXHAUSTED] Sutram state fetch timed out for [{session_id}] after {max_retries} attempts.")
                raise timeout_err

        except httpx.HTTPStatusError as http_err:
            logger.error(f"❌ [STATE_HYDRATION_FAILED] HTTP {http_err.response.status_code} for [{session_id}]: {http_err.response.text}")
            raise http_err

        except Exception as err:
            logger.error(f"💥 [STATE_HYDRATION_ERROR] Connection failed for [{session_id}]: {err}")
            raise err
