"""
Graph Database Client for Neo4j operations.

This module provides functionality for:
- Mission DNA persistence and retrieval
- Context bullet management and scoring
- Infrastructure fact storage and retrieval
- Shared blackboard operations for multi-agent coordination
- Template management with migration support
"""

import datetime
import json
import os
import uuid
from typing import Dict, Any, Optional, List, Literal, Union

import httpx
import yaml

from guardianhub import get_logger
from guardianhub.clients.sovereign_base_client import SovereignBaseClient
from guardianhub.config.settings import settings
from guardianhub.models.common.common import KeywordList
from guardianhub.models.mission_blueprint import MissionBlueprintDNA
from guardianhub.models.template.suggestion import TemplateSchemaSuggestion

# Module logger
logger = get_logger(__name__)
from opentelemetry import baggage


# guardianhub/clients/graph_db_client.py

class DiscordClient(SovereignBaseClient):
    """
    Sovereign Graph Database Client.
    Uses the shared Cluster HTTP Well for pooled Neo4j REST operations.
    """

    def __init__(self, shared_client: httpx.AsyncClient) -> None:
        """Initialize with the shared pool from the ServiceContainer."""
        # 1. Standardize on settings endpoints
        super().__init__(
            shared_client=shared_client,
            # From settings.endpoints (Vault yantram/yantram_external, or GH_ENDPOINTS__ / env), never a URL in
            # code: a webhook in the package is published with every release. Empty means no Discord.
            base_url=settings.endpoints.get("DISCORD_COMPLIANCE_WEBHOOK_URL")
            or os.getenv("DISCORD_WEBHOOK_URL") or "",
        )

    # ============================================================================
    # REFACTORED STRIKE METHODS
    # ============================================================================

    async def dispatch_discord_alert(self, content: Any):
        """Unified webhook notification dispatch with fast-fail local safety."""
        logger.info(f"[ SKIPPING DISCORD LOG] Dispatching Discord Alert: {content}")

        # try:
        #     if len(content) > 1900:
        #         content = content[:1900] + "\n...[truncated]"
        #     response =  await self._request(
        #         "POST",
        #         json=content,
        #         timeout=4.0
        #     )
        #     if response.status_code not in [200, 204]:
        #         logger.error(f"❌ Discord failed with {response.status_code}: {response.text}")
        #
        # except Exception as e:
        #     logger.warning(f"💥 [DISCORD WARN] Notification pipeline skipped: {e}")

    async def dispatch_discord_text(self, content: Any) -> bool:
        """Post `content` to the webhook. Returns True only when Discord accepted it (errors are logged, not raised).

        Off unless DISCORD_NOTIFICATIONS_ENABLED is true: nothing is posted and False is returned.
        """
        if os.getenv("DISCORD_NOTIFICATIONS_ENABLED", "false").strip().lower() not in ("1", "true", "yes"):
            logger.debug("[DISCORD] notifications disabled (DISCORD_NOTIFICATIONS_ENABLED); not posted")
            return False
        if len(content) > 1900:
            content = content[:1900] + "\n...[truncated]"
        try:
            # Posted directly: _request() parses JSON, and a successful webhook post is 204 with no body.
            response = await self._client.post(self._base_url, json={"content": content}, timeout=4.0)
            if response.status_code not in [200, 204]:
                logger.error(f"❌ Discord failed with {response.status_code}: {response.text}")
                return False
            return True
        except Exception as e:
            logger.error(f"❌ Discord network error: {e}")
            return False

    async def test(self):

        content = {
            "username": "Sutram Orcherstrator",
            "embeds": [
                {
                    "title": "Preflight",
                    "description": "Prefligt mission status.",
                    "url": "https://github.com",
                    "color": 3447003,
                    "fields": [
                        {
                            "name": "Environment",
                            "value": "Production"
                        },
                        {
                            "name": "Branch",
                            "value": "main",
                            "inline": "True"
                        }
                    ],
                    "thumbnail": {
                        "url": "https://imgur.com"
                    },
                    "footer": {
                        "text": "YantramOps Mission Ingition",
                        "icon_url": "https://imgur.com"
                    }
                }
            ]
        }

        await client.dispatch_discord_alert(content)


if __name__ == "__main__":
    # Verify environment variables are loaded

    client = DiscordClient(httpx.AsyncClient(
        limits=httpx.Limits(max_keepalive_connections=20, max_connections=100),
        timeout=settings.endpoints.get("GLOBAL_TIMEOUT", 30.0)
    ))
    import asyncio

    asyncio.run(client.test())
