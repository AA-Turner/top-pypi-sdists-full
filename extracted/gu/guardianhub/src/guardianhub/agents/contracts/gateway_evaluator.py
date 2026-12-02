# src/guardianhub/agents/contracts/gateway_evaluator.py

import json
import pkgutil
from typing import Dict, Any, List, Optional
from guardianhub import get_logger

logger = get_logger(__name__)

import json
import httpx
import asyncio
from typing import Dict, Any, List, Optional
from guardianhub import get_logger
from guardianhub.config.settings import settings
from guardianhub.clients.redis_client import SovereignRedisClient

logger = get_logger(__name__)
redis_client = SovereignRedisClient()


class CategoryGatewayResolver:
    def __init__(self, tenant_id: str = "SYSTEM_DEFAULT"):
        self.tenant_id = tenant_id
        self.registry_url = settings.endpoints.get("TOOL_REGISTRY_URL", "http://tools-registry.guardianhub.com")
        self.profiles: Dict[str, Any] = {}
        self.category_mapping: Dict[str, str] = {}
        self.gateway_matrix: Dict[str, Any] = {}

    async def hydrate_from_registry(self):
        """Fetches Gateway Definitions from the live API with Redis caching."""
        profiles_cache_key = f"gateway_profiles_{self.tenant_id}"
        configs_cache_key = f"gateway_configs_{self.tenant_id}"

        # 1. Check Redis Cache First
        cached_profiles = await redis_client.get(profiles_cache_key)
        cached_configs = await redis_client.get(configs_cache_key)

        if cached_profiles and cached_configs:
            self._parse_profiles(json.loads(cached_profiles))
            self._parse_configs(json.loads(cached_configs))
            return

        # 2. Cache Miss: Fetch from Live Registry API
        async with httpx.AsyncClient() as client:
            try:
                # Fetch Profiles
                prof_resp = await client.get(f"{self.registry_url}/gateways/profiles")
                prof_resp.raise_for_status()
                raw_profiles = prof_resp.json()

                # Fetch Configs
                conf_resp = await client.get(f"{self.registry_url}/gateways/configs")
                conf_resp.raise_for_status()
                raw_configs = conf_resp.json()

                # Process and Cache
                self._parse_profiles(raw_profiles)
                self._parse_configs(raw_configs)

                await redis_client.setex(profiles_cache_key, 300, json.dumps(raw_profiles))
                await redis_client.setex(configs_cache_key, 300, json.dumps(raw_configs))

                logger.info(f"✅ [GATEWAY_RESOLVER] Hydrated live gateways from Registry API.")
            except Exception as e:
                logger.error(f"❌ [GATEWAY_RESOLVER] Failed to reach Registry API: {e}")

    def _parse_profiles(self, raw_profiles: List[Dict]):
        """Transforms the array payload into efficient lookup dictionaries."""
        for profile in raw_profiles:
            if not profile.get("is_active"):
                continue

            p_key = profile["profile_key"]
            self.profiles[p_key] = profile

            for category in profile.get("category_mappings", []):
                self.category_mapping[category.upper()] = p_key

    def _parse_configs(self, raw_configs: List[Dict]):
        """Transforms the configs array into a lookup matrix."""
        for config in raw_configs:
            if not config.get("is_active"):
                continue
            # Map by the gateway name (e.g., 'SALARY', 'PROPOSAL')
            self.gateway_matrix[config["gateway_key"].upper()] = config

    def resolve_profile_key(self, mission_category: str) -> str:
        category_key = (mission_category or "").strip().upper()
        resolved_profile = self.category_mapping.get(category_key, "default_gateway_profile")
        logger.info(f"Resolving Gateway Profile for Category: '{category_key}' -> Profile: '{resolved_profile}'")
        return resolved_profile


    def _derive_target_role(self, actor_email: str) -> str:
        """Derives the UI target_role ('tenantadmin' or 'tenantuser') from the approver email."""
        actor_lower = (actor_email or "").lower()
        if "admin" in actor_lower:
            return "tenantadmin"
        elif "user" in actor_lower:
            return "tenantuser"
        return "all"

    def get_initial_gate_statuses(self, mission_category: str) -> List[Dict[str, Any]]:
        """
        Flattens gateway.json actors into an ordered list of gate items with derived UI target_roles.
        """
        profile_key = self.resolve_profile_key(mission_category)
        profile = self.profiles.get(profile_key, {})

        if not profile:
            logger.error(f"⚠️ [GATEWAY_RESOLVER] Profile '{profile_key}' not found for category '{mission_category}'.")
            return []

        enabled_gates = profile.get("enabled_gates", [])
        ordered_gate_items: List[Dict[str, Any]] = []

        for gate in enabled_gates:
            gate_upper = gate.upper()

            matrix_entry = None
            for k, v in self.gateway_matrix.items():
                if k.upper() == gate_upper or (gate_upper == "CONSENT" and k.upper() == "ENTITY"):
                    matrix_entry = v
                    break

            if matrix_entry and "Actors" in matrix_entry:
                actors = matrix_entry["Actors"]
                sorted_actors = sorted(actors, key=lambda x: x.get("Order", 999))

                for actor_info in sorted_actors:
                    actor_email = actor_info.get("Approver", "tenantadmin.testing3@yantramops.com")
                    initial_status = actor_info.get("Status", "PENDING").upper()
                    target_role = self._derive_target_role(actor_email)

                    ordered_gate_items.append({
                        "Gateway": gate_upper,
                        "Actor": actor_email,
                        "Status": initial_status,
                        "TargetRole": target_role,
                        "Entity": actor_info.get("ConsentEntity") or actor_info.get("Entity"),
                        "Message": "",
                        "Data": {

                        }
                    })
            else:
                ordered_gate_items.append({
                    "Gateway": gate_upper,
                    "Actor": "tenantadmin.testing3@yantramops.com",
                    "Status": "PENDING",
                    "TargetRole": "tenantadmin",
                    "Message": "",
                    "Data": {

                    }
                })

        # Convert the list to a pretty-printed JSON string
        pretty_gates = json.dumps(ordered_gate_items, indent=4)

        logger.info(f"[ GATE INITIAL LOADING] Gates :\n{pretty_gates}")
        return ordered_gate_items