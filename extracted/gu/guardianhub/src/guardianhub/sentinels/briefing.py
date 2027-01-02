"""
The chat message a mission from a signal starts with: Sutram's front door takes it (POST /chat/completions).
Moved unchanged from Dhruv (scout_orchestrator.py) for Sutram's own intake.
"""
import os
from typing import Any, Dict

# The user missions run as and are signed by: the agent account in the tenant (display name yantram-code-agent),
# not a seeded tenantadmin or the mailbox account.
MISSION_ACTOR = os.getenv("YANTRAM_AGENT_USER", "agent.github@yantramops.com")
# Used to build the briefing locally; not forwarded to Sutram (its context comes from the ledger)
LOCAL_ONLY_KEYS = {"target_entity", "anchored_telemetry", "macro_plan", "current_step"}


def request_body(payload: Dict[str, Any]) -> Dict[str, Any]:
    """payload: a mission's envelope (starting.start_missions)."""
    payload = {**payload, "invoked_by": "API"}
    session_id = payload.get("session_id") or payload.get("mission_reference_id")
    mission_ref_id = payload.get("mission_reference_id", session_id)
    tenant_id = payload.get("tenant_id", "testing3")
    source_user = payload.get("source_user") or MISSION_ACTOR

    # 🎯 2. DYNAMIC DOMAIN & PARAMETER EXTRACTION
    global_context_frame = payload.get("global_context_frame", "YantramOps AI Engine")
    # The envelope carries purpose_code (the DNA step's purpose); purpose_label is the older name
    purpose_label = payload.get("purpose_code") or payload.get("purpose_label") or "GENERAL_MISSION_DISPATCH"

    intent_raw = payload.get("sub_objective", "No explicit intent provided.")
    reasoning_raw = payload.get("reasoning", "")

    # 🎯 3. SYSTEM ROLE DYNAMICS
    frame_upper = global_context_frame.upper()

    if "DPDP" in frame_upper or "COMPLIANCE" in frame_upper or "DPDP" in intent_raw.upper():
        system_role = (
            "You are the YantramOps Compliance Governor. Your objective is to process "
            "data privacy and DPDP audit requests, inspect target file assets, and enforce "
            "statutory regulatory requirements."
        )
    elif "LEAD" in frame_upper:
        system_role = (
            "You are the YantramOps Lead Generation Governor. Your objective is to process corporate "
            "prospect profiles, analyze tech stack vulnerabilities, qualify enterprise SKUs, and route "
            "proposals to the Sovereign Lead Generation Specialist."
        )
    elif "OBSERVABILITY" in frame_upper or "AIOps" in frame_upper or "ITOM" in frame_upper or "K8S" in frame_upper:
        system_role = (
            "You are the YantramOps Autonomous AIOps SRE Governor. Your objective is to analyze Kubernetes pod exceptions "
            "(such as httpcore.ConnectError, DNS resolution failures, or resource saturation), "
            "evaluate fault vectors, and command the AIOps specialist to execute precise code inspection, "
            "hotfix patching, and stability verification."
        )
    else:
        system_role = (
            f"You are the YantramOps Governor for context frame '{global_context_frame}'. "
            f"Your goal is to execute the mission under strategy '{purpose_label}' based on the provided intent and reasoning."
        )

    # 🎯 4. UNBOX DETECTED ERRORS FROM STANDARDIZED CONTENT_PAYLOAD
    target_entity = payload.get("target_entity", {})
    content_payload = target_entity.get("content_payload", {}) if isinstance(target_entity, dict) else {}
    detected_errors = content_payload.get("detected_errors", [])

    error_lines_markdown = ""
    if detected_errors and isinstance(detected_errors, list):
        error_lines_markdown = "\n#### 🚨 Detected Error Traces / Stack Lines\n" + "\n".join(
            [f"- `{err}`" for err in detected_errors]
        ) + "\n"

    # 🎯 5. BUILD RICH MARKDOWN BRIEFING
    user_content = (
        f"### 📋 Mission Directive\n"
        f"**Objective**: {intent_raw}\n\n"
        f"#### 🌐 Operational Governance Context\n"
        f"- **Global Context Frame**: `{global_context_frame}`\n"
        f"- **Strategic Purpose**: `{purpose_label}`\n"
        f"- **Mission Reference ID**: `{mission_ref_id}`\n"
        f"- **Session ID**: `{session_id}`\n"
        f"- **Source User**: `{source_user}`\n"
        f"- **Assigned Tenant**: `{tenant_id}`\n\n"
        f"#### ⚙️ Diagnostic Reasoning & Execution Strategy\n"
        f"{reasoning_raw}\n\n"
        f"{error_lines_markdown}"
    )

    return {
        "messages": [
            {
                "role": "system",
                "content": system_role
            },
            {
                "role": "user",
                "content": user_content
            }
        ],
        # Heavy context stays in the mission ledger (payload["mission_board"] holds the reference)
        "incoming_payload": {k: v for k, v in payload.items() if k not in LOCAL_ONLY_KEYS},
        "stream": False
    }
