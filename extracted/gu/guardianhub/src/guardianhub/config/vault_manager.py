import httpx
import hvac
from typing import Any, Dict
import json
from pathlib import Path
import os

from guardianhub import get_logger
from guardianhub.clients.langfuse.manager import LangfuseManager
from guardianhub.config.settings import CoreSettings
from guardianhub.config.settings import settings
from guardianhub import DEFAULT_SYSTEM_TENANT_ID

logger = get_logger(__name__)


def mask_secrets(data: dict) -> dict:
    """Mask sensitive values for logging. Shows full keys, masks values."""
    if not data:
        return {}
    return {key: "***MASKED***" for key in data.keys()}


class VaultManager:
    def __init__(self):
        self.client = httpx.Client(
            base_url=settings.endpoints.VAULT_MANAGER_URL,
            timeout=120.0
        )
        current_dir = Path(__file__).parent.resolve()
        self.manifest_path = current_dir / "manifests" / "Infrastructure_keys_manifest.json"

        logger.debug(f"⚙️ [VaultManager Initialization] Manifest target path set to: {self.manifest_path}")
        if not self.manifest_path.exists():
            logger.error(f"❌ Infrastructure manifest not found at: {self.manifest_path}")
        else:
            logger.debug("📅 Infrastructure manifest verified successfully on disk.")

    async def sync_tenant_session(self, tenant_id: str) -> None:
        """
        Orchestrates atomic sync and config hydration for tenant execution context.
        """
        logger.debug(f"🔄 [Sync Start] Beginning atomic sync and config hydration for tenant_id: '{tenant_id}'")

        # ─── STEP 1: FORCE VAULT READING & UPDATING TO FINISH COMPLETELY ───
        # Handled synchronously to keep step order locked without coroutine slicing
        self.update_settings_from_vault(tenant_id)

        # ─── STEP 2: APPLY ENVIRONMENT OVERRIDES OVER THE TOP OF VAULT ───
        self.override_settings_from_env(tenant_id)

        logger.debug(f"🔄 [Sync End] Updated Vault Data and Overriden environment variable for tenant_id: '{tenant_id}'")

    def override_settings_from_env(self, tenant_id: str) -> None:
        """
        Applies environment variable overrides as the absolute highest priority.
        """
        from guardianhub.config.settings import settings

        logger.debug(f"🛡️  [Override Context] Running environment variable enforcement engine...")

        # Execute the zero-maintenance extraction mechanism (now a standard synchronous def)
        settings.apply_environment_overrides()

        logger.debug(f"🚀 [Hydration Complete] Tenant '{tenant_id}' sealed successfully.")

        # Force flush cached Langfuse states to reflect any newly applied variables
        LangfuseManager.reset()
        logger.debug("📊 [Manager Reset] LangfuseManager configuration state flushed.")

    def update_settings_from_vault(self, tenant_id: str) -> None:
        """
        Dynamically fetches secrets from Vault and hydrates the global settings object
        using the structural metadata defined explicitly within the infrastructure manifest.
        """
        try:
            logger.debug(f"🔄 [Vault Sync Start] Beginning vault sync and config hydration for tenant_id: '{tenant_id}'")
            # Same authentication as the settings bootstrap: Kubernetes auth first, then a static token from env
            from guardianhub.config.vault_source import vault_client
            client = vault_client(url=settings.vault.url)
            if client is None:
                logger.warning("⚠️ [Vault Handshake Failed] No Vault credentials; tenant sync skipped.")
                return

            logger.debug(f"📖 [Manifest Setup] Attempting to read manifest from filesystem: {self.manifest_path}")
            with open(self.manifest_path, 'r') as f:
                manifest = json.load(f)
            logger.debug(f"📋 [Manifest Loaded] Discovered {len(manifest)} outer category blocks.")

            namespace = "yantramops/tenants"
            block_counter = 0

            # Traverse the generic list-of-dicts structure of the manifest
            for category_block in manifest:
                block_counter += 1
                logger.debug(f"📦 [Processing Block #{block_counter}] Analysis started.")

                for category, services in category_block.items():
                    logger.debug(
                        f"📂 [Category Context] Context key: '{category}' possessing ({len(services)}) service configuration nodes.")

                    for service_config in services:
                        service_name = service_config.get("service", "UNKNOWN_SERVICE")
                        vault_sub_path = service_config.get("vault_path", "").lstrip('/')

                        logger.debug(f"⚙️  [Service Target] Compiling pathways for service: '{service_name}'")

                        tenant_path = f"{namespace}/{tenant_id}/{vault_sub_path}"
                        system_path = f"{namespace}/system/{vault_sub_path}"

                        logger.debug(f"   🔍 [Vault Routes Generated]")
                        logger.debug(f"      📍 Primary Tenant Route: {tenant_path}")
                        logger.debug(f"      📍 System Fallback Route: {system_path}")

                        # Read from Vault with fallback
                        service_data = self._read_vault_with_fallback(client, tenant_path, system_path)
                        if not service_data:
                            logger.warning(
                                f"   ⚠️  [Vault Empty] No backend structures retrieved for route mapping back to '{service_name}'. Skipping configuration step.")
                            continue

                        logger.debug(
                            f"   ✅ [Vault Read Success] Discovered payload with keys: {list(service_data.keys())} for service '{service_name}'")

                        # --- Dynamic Mapping Rules ---

                        # 1. Update Endpoint Specific Keys
                        required_urls = service_config.get("required_urls", [])
                        logger.debug(f"   🛠️  [Endpoints Evaluation] Required URL mappings to parse: {required_urls}")
                        for url_key in required_urls:
                            if url_key in service_data:
                                val = service_data[url_key]
                                setattr(settings.endpoints, url_key, val)
                                logger.debug(f"      🔗 [Endpoint Injected] settings.endpoints.{url_key} -> {val}")
                            else:
                                logger.debug(
                                    f"      ❌ [Missing URL Data] Manifest specified '{url_key}' but it was missing from the Vault dataset.")

                        # 2. Update Credential Specific Keys
                        required_cred_keys = service_config.get("required_cred_keys", [])
                        logger.debug(
                            f"   🔐 [Credentials Evaluation] Required credential key mappings to parse: {required_cred_keys}")
                        for cred_key in required_cred_keys:
                            if cred_key in service_data:
                                setattr(settings.credentials, cred_key, service_data[cred_key])
                                logger.debug(
                                    f"      🔑 [Credential Injected] settings.credentials.{cred_key} -> ***MASKED***")
                            else:
                                logger.debug(
                                    f"      ❌ [Missing Credential Data] Manifest specified '{cred_key}' but it was missing from the Vault dataset.")

                        # 3. Dynamic Path Resolution and Property Injection
                        settings_path = service_config.get("settings_path")
                        required_keys = service_config.get("required_keys", [])
                        logger.debug(
                            f"   ⚙️  [Dynamic Target Check] settings_path: '{settings_path}', required_keys: {required_keys}")

                        if settings_path and required_keys:
                            logger.debug(
                                f"      🔍 [Graph Navigation] Resolving target runtime entity for: settings.{settings_path}")
                            target_obj = self._resolve_settings_target(settings, settings_path)

                            if target_obj is not None:
                                logger.debug(
                                    f"      🎯 [Target Found] Dynamic assignment verified for object type: {type(target_obj)}")
                                for key in required_keys:
                                    if key in service_data:
                                        val = service_data[key]

                                        # Clean array string notations if applicable
                                        cleaned_val = self._sanitize_value(key, val)
                                        if cleaned_val != val:
                                            logger.debug(
                                                f"         🧼 [Value Sanitized] Field '{key}' cast from string to list collection.")

                                        # Determine attribute target naming convention (handles objects or dicts gracefully)
                                        self._set_dynamic_attribute(target_obj, key.lower(), cleaned_val)
                                    else:
                                        logger.debug(
                                            f"         ❌ [Value Absent] Expected value key '{key}' not found in retrieved secret packet.")
                        else:
                            logger.debug(
                                f"      ❌ [Graph Route Failure] Graph step resolution yielded None for: 'settings.{settings_path}'")

            logger.debug(
                f"🚀 [Vault Sync Success] Dynamic hydration fully applied for context tenant payload: {tenant_id}")

        except Exception as e:
            logger.error(
                f"❌ [Sync Critical Exception] Failed to dynamically process system settings runtime mutations: {e}",
                exc_info=True)

    def _read_vault_with_fallback(self, client, tenant_path: str, system_path: str):
        """Helper to try tenant path then system path"""
        try:
            res = client.secrets.kv.v2.read_secret_version(path=tenant_path)
            return res['data']['data']
        except Exception:
            try:
                res = client.secrets.kv.v2.read_secret_version(path=system_path)
                return res['data']['data']
            except Exception:
                return None

    def _resolve_settings_target(self, root_obj: Any, path_str: str) -> Any:
        """
        Dynamically navigates a dot-separated string representation of an object graph.
        Supports dictionary key lookups and object attributes.
        """
        try:
            current = root_obj
            for part in path_str.split('.'):
                if isinstance(current, dict):
                    current = current[part]
                else:
                    current = getattr(current, part)
            return current
        except Exception as e:
            logger.error(f"⚠️ Could not resolve target path 'settings.{path_str}': {e}")
            return None

    def _set_dynamic_attribute(self, target: Any, key: str, value: Any) -> None:
        attr_name = key.lower()
        if hasattr(target, attr_name):
            logger.debug(f"         ✅ [Injected Property] Assigned mapping attribute '{attr_name}' to system target.")
            setattr(target, attr_name, value)
        else:
            logger.warning(
                f"         ⚠️  [Protected Fallback] Cannot set structural property '{attr_name}' safely on type {type(target)}.")

    def _sanitize_value(self, key: str, value: Any) -> Any:
        """Normalizes and safely translates serialization mismatches like stringified lists."""
        if isinstance(value, str) and ("collection" in key.lower() or value.startswith("[")):
            try:
                parsed = json.loads(value)
                if isinstance(parsed, list):
                    return parsed
            except json.JSONDecodeError:
                if "," in value:
                    return [v.strip() for v in value.split(",")]
        return value