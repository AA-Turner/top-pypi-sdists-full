import os
import httpx
from typing import Dict, Any, List, Optional
import logging
import json
from guardianhub.config.settings import settings
from guardianhub import get_logger

logger = get_logger(__name__)


class GatewayUtility:

    @staticmethod
    def load_salary_questionnaire_json(profile_key: str = "salary_compliance_profile") -> Dict[str, Any]:
        """
        Dynamically fetches questionnaire configurations and question items from the DB
        via tool-registry-service to construct the SDUI tree JSON specification.
        """
        registry_url = settings.endpoints.get("TOOL_REGISTRY_URL", "http://tools-registry.guardianhub.com")

        try:
            with httpx.Client(timeout=5.0) as client:
                profile_resp = client.get(f"{registry_url}/questions/profiles")
                items_resp = client.get(f"{registry_url}/questions/configs")

                if profile_resp.status_code == 200 and items_resp.status_code == 200:
                    profiles = profile_resp.json()
                    all_items = items_resp.json()

                    target_profile = next(
                        (p for p in profiles if p.get("profile_key") == profile_key),
                        profiles[0] if profiles else None
                    )

                    if target_profile:
                        enabled_keys = set(target_profile.get("enabled_question_keys", []))
                        active_items = [item for item in all_items if item.get("question_key") in enabled_keys]

                        grouped_sections: Dict[str, List[Dict[str, Any]]] = {}
                        standalone_items: List[Dict[str, Any]] = []

                        for item in active_items:
                            formatted_item = {
                                "id": item.get("question_key"),
                                "type": item.get("type", "input_text"),
                                "label": item.get("label"),
                                "placeholder": item.get("placeholder"),
                                "description": item.get("description"),
                                "content": item.get("content"),
                                "options": item.get("options", [])
                            }
                            formatted_item = {k: v for k, v in formatted_item.items() if v is not None}

                            group = item.get("section_group")
                            if group:
                                if group not in grouped_sections:
                                    grouped_sections[group] = []
                                grouped_sections[group].append(formatted_item)
                            else:
                                standalone_items.append(formatted_item)

                        tree_items = []
                        for group_id, child_items in grouped_sections.items():
                            section_title = group_id.replace("section_", "").replace("_", " ").title()
                            tree_items.append({
                                "id": group_id,
                                "type": "group",
                                "label": section_title,
                                "items": child_items
                            })

                        tree_items.extend(standalone_items)

                        constructed_spec = {
                            "type": target_profile.get("ui_type", "dynamic_tree_ui"),
                            "profile_key": target_profile.get("profile_key"),
                            "title": target_profile.get("profile_name"),
                            "description": target_profile.get("description"),
                            "items": tree_items,
                            "actions": target_profile.get("actions_config", [])
                        }
                        logger.info(f"⚡ [DB_LOADER_SUCCESS] Dynamically built SDUI spec from DB for [{profile_key}]")
                        return constructed_spec

        except Exception as db_err:
            logger.warning(f"⚠️ [DB_LOADER_WARN] Could not load SDUI from DB ({db_err}).")

        return {}

    @staticmethod
    def load_gate_approval_card_json(
            gate_name: str = "PROPOSAL",
            status: str = "PENDING",
            actor_email: str = "tenantadmin@yantramops.com"
    ) -> Dict[str, Any]:
        """
        Dynamically constructs the interactive SDUI card for generic gate approvals.
        """
        gate_upper = gate_name.upper()
        actor_lower = actor_email.lower()
        target_role = "tenantadmin" if "admin" in actor_lower else ("tenantuser" if "user" in actor_lower else "all")

        return {
            "type": "dynamic_tree_ui",
            "title": f"🚦 {gate_upper} GATE AUTHORIZATION",
            "description": f"Approval required by {actor_email} to advance mission execution.",
            "items": [
                {
                    "id": f"{gate_name.lower()}_approval_callout",
                    "type": "info_callout",
                    "label": f"Action Required ({actor_email})",
                    "content": f"Please approve {gate_upper} for processing further. Current status: {status.upper()}.",
                    "target_role": target_role
                }
            ],
            "actions": [
                {
                    "id": f"btn_{gate_name.lower()}_reject",
                    "label": f"Reject {gate_upper}",
                    "action_key": f"{gate_name.lower()}_reject",
                    "variant": "destructive",
                    "target_role": target_role,
                    "action_payload": {
                        "url": "${API_CONFIG.CONSENT_SERVICE_URL}/v1/mission/gateway/clearance",
                        "method": "POST",
                        "headers": {"Content-Type": "application/json", "X-Tenant-ID": "{tenant_id}"},
                        "data": {
                            "source": "UI_GATEWAY_CARD",
                            "session_id": "{session_id}",
                            "gate": gate_upper,
                            "status": "REJECTED",
                            "actor": "{user_id}",
                            "handshake_status": f"{gate_upper}_REJECTED"
                        }
                    }
                },
                {
                    "id": f"btn_{gate_name.lower()}_approve",
                    "label": f"Approve {gate_upper}",
                    "action_key": f"{gate_name.lower()}_approve",
                    "variant": "success",
                    "target_role": target_role,
                    "action_payload": {
                        "url": "${API_CONFIG.CONSENT_SERVICE_URL}/v1/mission/gateway/clearance",
                        "method": "POST",
                        "headers": {"Content-Type": "application/json", "X-Tenant-ID": "{tenant_id}"},
                        "data": {
                            "source": "UI_GATEWAY_CARD",
                            "session_id": "{session_id}",
                            "gate": gate_upper,
                            "status": "APPROVED",
                            "actor": "{user_id}",
                            "handshake_status": f"{gate_upper}_APPROVED"
                        }
                    }
                }
            ]
        }

    @staticmethod
    def load_gate_status_update_card_json(
            gate_name: str,
            status: str,
            actor_name: str = "System",
            custom_msg: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Constructs the read-only SDUI historical receipt for cleared gates.
        """
        status_upper = str(status or "PENDING").upper()
        gate_upper = str(gate_name or "PROPOSAL").upper()
        is_approved = status_upper in ["APPROVED", "APPROVE"]
        title_icon = "✅" if is_approved else "❌"

        content_message = custom_msg or f"Gate '{gate_upper}' was marked as {status_upper} by {actor_name}."

        return {
            "type": "dynamic_tree_ui",
            "title": f"{title_icon} {gate_upper} Gate {status_upper}",
            "description": f"Phase {status_upper.lower()} by {actor_name}.",
            "items": [
                {
                    "id": f"receipt_{gate_name.lower()}",
                    "type": "info_callout",
                    "label": f"Clearance {status_upper.title()}",
                    "content": content_message
                }
            ],
            "actions": []
        }

    @staticmethod
    async def trigger_sutram_chat_stream_util(payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Streams the raw JSON SDUI schema to Sutram so the React frontend can render it natively.
        """
        session_id = payload.get("session_id")
        from guardianhub.tenancy import require_tenant
        tenant_id = require_tenant(payload.get("tenant_id"), what=f"the SDUI stream of {session_id}")
        actor = payload.get("actor", "tenantadmin.testing3@yantramops.com")
        mission_context = payload.get("mission_context", {})

        questionnaire_config = payload.get("questionnaire_config", {})

        # We dump the raw schema directly into the message for React to catch
        questionnaire_config_str = json.dumps(questionnaire_config)

        auth_token = payload.get("auth_token", "")
        sutram_base_url = settings.endpoints.get("SUTRAM_SERVICE_URL", "http://127.0.0.1:7002")
        stream_url = f"{sutram_base_url}/api/v1/chat/stream"

        from guardianhub.agents.auth import caller_auth_headers
        headers = {
            "Content-Type": "application/json",
            "X-Tenant-ID": tenant_id,
            "X-User-Email": actor,
            **caller_auth_headers(),   # the agent itself; a user's token below, when there is one, comes first
        }
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"

        body = {
            "message": questionnaire_config_str,
            "conversation_id": session_id,
            "mission_context": mission_context
        }

        logger.info(f"📡 [CHAT STREAM UTILITY] Streaming SDUI payload to {stream_url} for session: {session_id}")

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(stream_url, json=body, headers=headers)
                if not response.is_success:
                    logger.error(f"❌ [CHAT STREAM FAILED] Status: {response.status_code} | Detail: {response.text}")
                    return {"success": False, "status_code": response.status_code, "error": response.text}

                logger.info(f"🟢 [CHAT STREAM SUCCESS] Stream endpoint acknowledged session: {session_id}")
                return {"success": True, "status_code": response.status_code, "session_id": session_id}
        except Exception as e:
            logger.error(f"❌ [CHAT STREAM EXCEPTION] Failed to dispatch stream payload: {str(e)}")
            return {"success": False, "error": str(e)}

    @staticmethod
    async def evaluate_and_trigger_auto_clearance_util(
            session_id: str,
            tenant_id: str,
            active_gates: List[str]
    ) -> bool:
        """
        Dynamically clears the exact gates required by the active mission profile.
        """
        env_val = os.environ.get("Gateway_Auto_Approved", "false").lower()
        if env_val not in ("true", "1", "yes"):
            return False

        if not active_gates:
            logger.info("⏸️ No active gates supplied. Skipping auto-clearance framework.")
            return False

        logger.info(f"⚡ Gateway_Auto_Approved is true! Initializing remote clearance for: {active_gates}")

        consent_service = settings.endpoints.get("CONSENT_MANAGEMENT_AGENT")
        url = f"{consent_service}/v1/mission/gateway/clearance/all"
        from guardianhub.agents.auth import agent_auth_headers

        headers = {
            "accept": "application/json", "X-Tenant-ID": tenant_id, "Content-Type": "application/json",
            **agent_auth_headers(),  # agent-to-agent identity for the consent agent
        }

        api_body = {
            "session_id": session_id,
            "gateways": [{"gate": gate, "status": "APPROVED"} for gate in active_gates]
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=api_body, headers=headers, timeout=12.0)
                response.raise_for_status()
                logger.info(f"✅ Global clearance service responded successfully (HTTP {response.status_code})")
                return True
        except Exception as e:
            logger.error(f"❌ Failed to execute remote gateway auto-clearance sequence: {str(e)}")
            return False