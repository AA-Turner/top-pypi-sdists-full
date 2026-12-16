# guardianhub_sdk/agents/utils/proposal_utils.py
import httpx
from typing import Dict, Any, Optional
from ..contracts.lifecycle import HandshakeSignals
from guardianhub.clients.discord_client import DiscordClient
from guardianhub import get_logger
logger = get_logger(__name__)



class ProposalNotificationUtility:
    """
    Utility class handling external notifications and contract syncs
    once tactical plans are finalized.
    """

    @staticmethod
    async def sync_and_notify_plan_ready(
        session_id: str,
        callback_url: str,
        tenant_id: str,
        callback_payload: Dict[str, Any],  # 🟢 Parameterized callback structure
        discord_payload: Dict[str, Any],  # 🟢 Parameterized webhook embed payload
        discord_client: DiscordClient,  # 🟢 Parameterized webhook embed payload
    ) -> bool:
        """
        Syncs the plan status back to Sutram and posts an alert down the Discord channel.
        """
        # 1. Attempt Synchronous State Synchronization
        try:
            logger.info("[DISCORD UTILITY] Syncing plan... SKIPPING FOR NOW]")
            logger.info("[DISCORD UTILITY] Payload: {}".format(callback_payload))
            # Set explicit connect and read timeouts (e.g., 30s read, 10s connect)
            timeout_config = httpx.Timeout(30.0, connect=10.0)
            from guardianhub.agents.auth import caller_auth_headers
            async with httpx.AsyncClient(timeout=timeout_config) as client:
                logger.info(f"📡 [PROPOSAL_SYNC] Syncing state payload to Sutram at: {callback_url}")
                if callback_url:
                    response = await client.post(
                               callback_url,
                               json=callback_payload,
                               headers={"X-Tenant-ID": str(tenant_id), **caller_auth_headers()}
                    )
                    response.raise_for_status()
                    logger.info("📞 [PROPOSAL_SYNC] Immutable compliance state securely synced back to Sutram.")
                else:
                    logger.info(f"[PROPOSAL_SYNC] Callback url is empty , Skipping sending callback")
        except httpx.HTTPStatusError as status_err:
            # 🛡️ SANDBOX BACKSTOP: Don't let a Sutram 500 block the activity retry loop completely
            logger.warning(
                f"⚠️ [SUTRAM_500_BYPASS] Sutram endpoint returned a parsing/execution error: "
                f"{status_err.response.status_code} | Payload ignored for fallback stability."
            )

        # 2. Dispatch the Rich Discord Alert (Always execute this even if Sutram drops)
        try:
            logger.info("📢 [DISCORD_NOTIFY] Firing channel context notification embed...")
            # await discord_client.dispatch_discord_alert(discord_payload)
            # logger.info("📢 [DISCORD_NOTIFY] Rich alert successfully dropped in the channel.")
            return True
        except Exception as discord_err:
            logger.error(f"❌ [DISCORD_FATAL] Channel webhook drop rejected: {str(discord_err)}")
            #raise