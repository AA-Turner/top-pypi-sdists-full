"""
Ashtadhyayi Client with persistent connection pooling and graceful error handling.
"""

from typing import Dict, Any, List, Optional
import httpx
from urllib.parse import quote

from guardianhub.config.settings import settings
from guardianhub.logging import get_logger
from guardianhub.clients.sovereign_base_client import SovereignBaseClient

logger = get_logger(__name__)


class AshtadhyaiiClient(SovereignBaseClient):
    """
    Ashtadhyayi client wrapper with persistent HTTP/2 connection management,
    Ashtadhyayi engine compilation, and Tool Registry Námpada queries.
    """

    def __init__(self, shared_client: httpx.AsyncClient) -> None:
        """Initialize with the shared HTTP client pool from the ServiceContainer."""
        self.initialized = False
        self.client = None

        super().__init__(
            shared_client=shared_client,
            base_url=settings.endpoints.get("ASHTADHYAYI_SERVICE", "http://ashtadhyayi.guardianhub.com")
        )

    # -------------------------------------------------------------------------
    # 📜 1. SŪTRA COMPILATION
    # -------------------------------------------------------------------------
    async def compile_sutra(self, compile_payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Deterministically compiles mission parameters, intent roots, and CMDB topology edges
        into a fully bound Sūtra execution manifest via the remote Ashtadhyayi service.
        """
        try:
            response = await self._request(
                "POST",
                "/api/v1/compile/sutra",
                json=compile_payload
            )

            if isinstance(response, dict):
                if response.get("status") == "SUCCESS" or "compilation_status" in response or "steps" in response:
                    return response
                if response.get("status_code", 200) < 400:
                    return response

            logger.warning(f"⚠️ Ashtadhyayi compile/sutra returned non-standard payload: {response}")
            return response if isinstance(response, dict) else {}
        except Exception as e:
            logger.error(f"❌ Failed to compile Sūtra remotely: {str(e)}", exc_info=True)
            return {}

    # -------------------------------------------------------------------------
    # 🔍 2. GAṆA & DHĀTU RESOLUTION
    # -------------------------------------------------------------------------
    async def resolve_gana(self, resolve_payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Resolves Gaṇapāṭha classifications and Dhātu roots dynamically for an incoming intent or CI class.
        """
        try:
            response = await self._request(
                "POST",
                "/api/v1/resolve/gana",
                json=resolve_payload
            )

            if isinstance(response, dict):
                if response.get("gana_key") or response.get("primary_root") or response.get("status") == "SUCCESS":
                    return response
                if response.get("status_code", 200) < 400:
                    return response

            logger.warning(f"⚠️ Ashtadhyayi resolve/gana returned non-standard payload: {response}")
            return response if isinstance(response, dict) else {}
        except Exception as e:
            logger.error(f"❌ Failed to resolve Gaṇa remotely: {str(e)}", exc_info=True)
            return {}

    # -------------------------------------------------------------------------
    # 🏛️ 3. SANSKRIT MAHĀVĀKYA COMPILATION
    # -------------------------------------------------------------------------
    async def compile_mahakavya(self, mahavakya_payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Synthesizes an authentic Sanskrit Mahāvākya and evaluates alert storm elision
        via Sūtra 1.1.60 (Adarśanaṁ Lopaḥ) through the remote Ashtadhyayi service.
        """
        try:
            response = await self._request(
                "POST",
                "/api/v1/compile/mahakavya",
                json=mahavakya_payload
            )

            if isinstance(response, dict):
                if response.get("status") == "SUCCESS" or "ingress_compilation" in response or "mahavakya_structure" in response:
                    return response
                if response.get("status_code", 200) < 400:
                    return response

            logger.warning(f"⚠️ Ashtadhyayi compile/mahakavya returned non-standard payload: {response}")
            return response if isinstance(response, dict) else {}
        except Exception as e:
            logger.error(f"❌ Failed to compile Sanskrit Mahāvākya remotely: {str(e)}", exc_info=True)
            return {}

    # -------------------------------------------------------------------------
    # 📦 4. LIVE NÁMPADA & TOOL REGISTRY QUERIES
    # -------------------------------------------------------------------------
    async def get_nampada_by_class(self, target_ci_class: str) -> Optional[Dict[str, Any]]:
        """
        Fetches live Námpada metadata directly from PostgreSQL by CMDB CI class.
        Used by ContextAssemblyEngine to resolve complete service ontologies.
        """
        try:
            clean_class = quote(target_ci_class.strip(), safe='')
            response = await self._request(
                "GET",
                f"/ashtadhyayi/nampadas/by-class/{clean_class}"
            )
            if isinstance(response, dict) and response.get("target_ci_class"):
                return response
            return None
        except Exception as e:
            logger.debug(f"⚠️ Námpada lookup miss for class '{target_ci_class}': {e}")
            return None

    async def query_nampadas(self, filters: Dict[str, Any], skip: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Executes a dynamic JSONB query against the Ashtadhyayi Námpada registry.
        """
        try:
            payload = {"filters": filters, "skip": skip, "limit": limit}
            response = await self._request(
                "POST",
                "/ashtadhyayi/nampadas/query",
                json=payload
            )
            if isinstance(response, list):
                return response
            return []
        except Exception as e:
            logger.error(f"❌ Failed to query Námpadas remotely: {e}")
            return []

    # -------------------------------------------------------------------------
    # 📥 5. TOOL REGISTRATION
    # -------------------------------------------------------------------------
    async def register_agent_mcp_tools(self, manifest_payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Registers specialist MCP tool definitions into the Ashtadhyayi Sūtra compilation matrix.
        """
        try:
            response = await self._request(
                "POST",
                "/api/v1/registry/tools",
                json=manifest_payload
            )
            return response if isinstance(response, dict) else {"status": "SUCCESS"}
        except Exception as e:
            logger.error(f"❌ Failed to register MCP tools remotely: {e}")
            return {"status": "FAILED", "error": str(e)}