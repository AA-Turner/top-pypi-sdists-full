import httpx
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, List, Union


from guardianhub.config.settings import settings
from guardianhub.models.template.agent_plan import MacroPlan, MissionRequest


class ConsentUtility:
    """
    Utility to isolate and handle the DPDP Statutory Consent compliance pipelines.
    Converts incoming payload structures into structured holding halts to the consent-management-service.
    """

    @staticmethod
    async def process_and_dispatch_consent(
            state: Union[Dict[str, Any], Any],
            dna_blueprint: Any,
            tenant_id: str,
            user_id: str,
            current_token: str,
            agent_service_map: Dict[str, str],
            existing_obs: List[Dict[str, Any]],
            logger: Any
    ) -> Dict[str, Any]:
        """
        Builds the compliance holding structures, fires a MissionRequest payload
        to the consent management engine, and drops the node context into structural hibernation.
        """
        session_id = state.session_id
        logger.info("[PREFLIGHT] CONSENT REQUIRED FOR THE DNA")

        # 🟢 LOCAL DEF: Safe extraction helper to prevent attribute crashes
        def get_val(obj, key, default=None):
            if obj is None:
                return default
            if isinstance(obj, dict):
                return obj.get(key, default)
            return getattr(obj, key, default)

        target_entities = state.get("target_entities", [])
        target_asset = target_entities[0] if target_entities else "hardcoded_file.xlsx"
        # 🟢 FIX: Resilient extraction for dna_blueprint property values
        mission_category = get_val(dna_blueprint, "mission_category")
        template_id = get_val(dna_blueprint, "template_id") or get_val(state, "template_id") or "unknown_template"

        required_purposes = [mission_category.upper()] if mission_category else ["GENERAL_RECON"]

        logger.warning(f"⏳ [PREFLIGHT_HOLD] No approved mapping found. Generating validation ticket record...")

        # 🟢 FIX: Safe attribute extraction with multiple fallbacks
        template_id = get_val(dna_blueprint, "template_id") or get_val(state, "template_id") or "unknown_template"
        sub_objective = state.sub_objective or f"Performing consent validation for {session_id}"
        probe_report = {}

        # Default static mapping placeholders for enforcement engine layout tracking
        steps = [
            {
                "step_id": "string",
                "step_name": "string",
                "action_name": "string",
                "action_input": {"additionalProp1": {}},
                "intervention_workflow_name": "string",
                "dependencies": ["string"],
                "status": "pending",
                "session_id": "string",
                "agent_name": "string",
                "is_dry_run": False
            }
        ]

        macro_plan_obj = MacroPlan(
            steps=steps,
            probe_report=probe_report,
            reflection=state.assigned_mission or "Executing consent validation",
            confidence_score=1.0
        )

        filename = "hard_coded_file.txt"
        file_location = "hard_coded_file_location"
        active_agent = "consent-management-service"
        callback = settings.endpoints.get("SUTRAM_CALLBACK_URL")
        logger.info(f"[SPECIALIST : CONSENT UTILS : CALLBACK URL ] {callback}")

        consent_session_id = f"Consent-{session_id}"

        mission_payload = MissionRequest(
            session_id=consent_session_id,
            trace_id=state.trace_id,
            agent_name=active_agent,
            template_id=template_id,
            sub_objective=sub_objective,
            macro_plan=macro_plan_obj,
            callback_url=callback,
            metadata={
                "tenant_id": tenant_id,
                "session_id": consent_session_id,
                "user_id": user_id,
                "template_id": template_id,
                **state.metadata,
                "consent_data": {
                    "targetEntity": filename,
                    "target_location": file_location,
                    "approver": user_id,
                    "entity_type": "File",
                    "purpose": required_purposes
                }
            }
        )

        logger.info(f"🔍 [TEMPORAL_DEBUG] MissionRequest created:")
        logger.info(f"  - agent_name: {mission_payload.agent_name}")
        logger.info(f"  - template_id: {mission_payload.template_id}")
        logger.info(f"  - callback_url: {mission_payload.callback_url}")

        logger.info(f"🎯 [MISSION_PAYLOAD] Mission payload ready for manual invocation")
        logger.debug(f"🎯 [MISSION_PAYLOAD] {json.dumps(mission_payload.model_dump(), indent=2)}")

        agent_url = f"{agent_service_map.get(active_agent)}/v1/mission/propose"

        logger.info(f"[ Consent flow] Check for agent service map : {agent_service_map}")
        logger.info(f"🔍 [TEMPORAL_DEBUG] Preparing HTTP request:")
        logger.info(f"  - agent_url: {agent_url}")
        logger.info(f"  - tenant_id: {tenant_id}")

        from guardianhub.agents.auth import agent_auth_headers

        headers = {
            "X-Tenant-ID": str(tenant_id),
            "X-Yantram-Token": str(current_token) if current_token else "",
            "Authorization": str(current_token) if current_token else "",
            **agent_auth_headers(),  # identifies this agent if no user token is available
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(
                agent_url,
                json=mission_payload.model_dump(),
                headers=headers,
                timeout=30.0
            )
            logger.info(f"🔍 [TEMPORAL_DEBUG] HTTP Response:")
            logger.info(f"  - status_code: {response.status_code}")
            logger.info(f"  - response_text: {response.text[:500]}...")
            response.raise_for_status()

        logger.info(f"✅ [TEMPORAL_DEBUG] HTTP request successful!")

        logger.info(f"🔍 [TEMPORAL_DEBUG] Updating plan status to 'running'")
        # Ensure state has an active macro_plan list, fallback safely if unassigned
        state_macro_plan = state.macro_plan or []
        updated_plan = [
            {**step, "status": "running", "dispatched_at": datetime.now(timezone.utc).isoformat()}
            for step in state_macro_plan
        ]

        logger.info("🔍 [TEMPORAL_DEBUG] Final return state: status: hibernating")

        new_obs = {
            "id": f"pre_{uuid.uuid4().hex[:4]}",
            "name": "preflight_check",
            "status": "hibernating",
            "data": {
                "action": "Halted. Pending approval.",
                "session_id": session_id,
                "target_entity": target_asset
            }
        }

        return {
            "status": "hibernating",
            "validation_result": "fallback",
            "handshake_status": "PENDING_CONSENT",
            "error": f"Compliance Authorization Mandated. Awaiting activation for verification session_id: {session_id}",
            "observations": [new_obs],
            "metadata": {
                **state.metadata,
                "mission_dna": dna_blueprint,
                "session_id": session_id,
                "fallback_reason": "DPDP_STATUTORY_CONSENT_REQUIRED"
            }
        }