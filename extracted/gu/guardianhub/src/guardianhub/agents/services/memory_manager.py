from datetime import datetime
from typing import Any, Dict, List, Optional

from guardianhub import get_logger
from guardianhub.config.settings import settings, model_for
from guardianhub.agents.services.episodic_manager import EpisodicManager
from guardianhub.clients.llm_client import LLMClient
from guardianhub.models.mission_blueprint import MissionBlueprintDNA
from guardianhub.agents.mission_ledger import memory_op  # memory ops as mission steps

logger = get_logger(__name__)

from guardianhub.agents.managed_prompts import register_default, system_prompt  # noqa: E402

KEYWORDS_PROMPT = register_default("specialist/search-keywords",
                                   "Analyze the request and extract technical search entity keywords.")


class MemoryManager:

    def __init__(self, llm_client: LLMClient, episodic_manager: EpisodicManager):
        self.llm_client = llm_client
        self.librarian = episodic_manager

    @memory_op("memory", "read")
    async def get_reasoning_context(
            self,
            query: str,
            template_id: str,
            intent_bundle: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        DNA & EXPECTATION-GOVERNED MEMORY ENGINE
        Ingests MissionBlueprintDNA and intent_bundle to scope
        Satya (Facts), Dharma (Beliefs), and Leela (Episodes) across DNA lineages.
        """
        intent = intent_bundle or {}

        # ─── 1. EXTRACT DNA & ANCHORS FROM BUNDLE ───
        raw_dna = intent.get("mission_dna", {})
        dna = (
            MissionBlueprintDNA.model_validate(raw_dna)
            if isinstance(raw_dna, dict) and raw_dna
            else raw_dna
        )

        expectation_contract = intent.get("dna_expectation_contract", {})
        purpose_label = expectation_contract.get("purpose_label") or (
            dna.metadata.get("purpose_label") if dna else "GENERIC_OPTIMIZATION"
        )
        executor = expectation_contract.get("target_downstream_executor", "ASHTADHYAYI_RULE_ENGINE")
        expectation_schema = expectation_contract.get("expectation_schema", {})

        # DNA Anchors
        archetype = dna.archetype if dna else "GENERAL"
        if isinstance(dna, dict):
            lineage_key = dna.get("lineage_key")
        else:
            lineage_key = getattr(dna, "lineage_key", None)

        # Sanitize context_domains
        context_domains = [
            d for d in ((dna.required_context_domains if dna else []) or intent.get("target_domains", []))
            if not str(d).startswith("{{") and not str(d).endswith("}}")
        ]
        safety_constraints = dna.safety_constraints if dna else ["Read-Only by default"]

        session_id = intent.get("session_id")
        from guardianhub.tenancy import current_tenant
        tenant_id = current_tenant(intent.get("tenant_id"), dna.tenant_id if dna else None)

        logger.info(
            f"🧠 [DNA MEMORY REASONING] Template: [{template_id}] | Lineage: [{lineage_key}] | "
            f"Purpose: [{purpose_label}] | Executor: [{executor}] | Domains: {context_domains}"
        )

        # ─── 2. KEYWORD CONSOLIDATION ───
        approved_keywords = intent.get("approved_keywords", [])
        if dna:
            approved_keywords.extend([dna.title, dna.mission_category, dna.lineage_key])

        schema_keys = list(expectation_schema.get("properties", {}).keys())
        extracted_keywords = await self._extract_search_keywords(query)
        final_keywords = list(set(approved_keywords + extracted_keywords + schema_keys + context_domains))

        # ─── 3. SATYA (Facts) — Scoped by Lineage & Domains ───
        logger.info(f"🐢 [SATYA] Fetching facts for domains {context_domains} with keywords {final_keywords[:5]}")
        facts = await self.librarian.get_infrastructure_facts(
            tenant_id=tenant_id,
            session_id=session_id,
            template_id=template_id,
            lineage_key=lineage_key,
            keywords=final_keywords,
            target_domains=context_domains
        )

        # ─── 4. DHARMA (Beliefs/Lessons) — Governed by Safety Constraints ───
        logger.info(
            f"⚖️ [DHARMA] Harvesting lessons for Archetype [{archetype}] under constraints {safety_constraints}")
        raw_beliefs = await self.librarian.get_ace_lessons(
            tenant_id=tenant_id,
            template_id=template_id,
            lineage_key=lineage_key,
            fingerprint=intent.get("fingerprint"),
            entities=intent.get("entities")         # what the mission is about, as 'namespace/workload'
        ) if tenant_id else []          # no tenant known: nobody's lessons, rather than everybody's
        beliefs = self._filter_beliefs_by_safety(raw_beliefs, safety_constraints)

        # ─── 5. LEELA (Episodes) — Lineage-Scoped Vector Parallel Recall ───
        logger.info(
            f"📖 [LEELA] Recalling parallel narratives for Lineage [{lineage_key}] / Template [{template_id}]...")
        episodes = await self.librarian.get_recent_episodes(
            query_text=query,
            template_id=template_id,
            lineage_key=lineage_key
        )

        # ─── 6. CONSTRUCT UNIFIED REASONING CONTEXT ───
        return {
            "facts": facts,
            "beliefs": beliefs,
            "episodes": episodes,
            "mission_dna": dna.model_dump() if hasattr(dna, "model_dump") else dna,
            "dna_expectation_contract": expectation_contract,
            "governance_boundary": {
                "purpose_label": purpose_label,
                "target_downstream_executor": executor,
                "safety_constraints": safety_constraints,
                "auth_level_required": dna.auth_level_required if dna else 1,
                "estimated_blast_radius": dna.estimated_blast_radius if dna else "Entity",
            },
            "metadata": {
                "assembled_at": datetime.utcnow().isoformat(),
                "template_id": template_id,
                "lineage_key": lineage_key,
                "archetype_applied": archetype,
                "purpose_label": purpose_label,
            }
        }

    def _filter_beliefs_by_safety(self, beliefs: List[Dict], safety_constraints: List[str]) -> List[Dict]:
        """Prunes mutating beliefs if DNA enforces Read-Only constraints."""
        is_read_only = any("read-only" in str(c).lower() for c in safety_constraints)
        actionable = []
        for b in beliefs:
            if is_read_only and "mutation" in str(b.get("type", "")).lower():
                continue
            b["is_actionable"] = True
            actionable.append(b)
        return actionable

    async def _extract_search_keywords(self, query: str) -> List[str]:
        """Extracts technical search entities from prompt query."""
        try:
            result = await self.llm_client.invoke_structured_model(
                user_input=query,
                system_prompt_template=await system_prompt("specialist/search-keywords", KEYWORDS_PROMPT, layers=False),
                response_model_name="KeywordList",
                model_key=model_for("keywords")
            )
            return result.keywords if hasattr(result, "keywords") else []
        except Exception:
            words = query.lower().replace("?", "").split()
            return [w for w in words if len(w) > 3][:5]

    @memory_op("memory", "write")
    async def assimilate_proposal(self, current_metadata: Dict, proposal_payload: Dict) -> Dict:
        """[DHARMA INGESTION] Standardizes how the Architect's plan enters the memory context."""
        session_id = proposal_payload.get("session_id", "unknown")
        logger.info(f"🧠 [MEMORY] Assimilating Tactical Proposal for session {session_id}")

        raw_steps = proposal_payload.get("macro_plan", [])
        sanitized_plan = []

        for i, step in enumerate(raw_steps):
            s_copy = step.copy() if isinstance(step, dict) else {"raw": str(step)}
            s_copy["status"] = "pending"
            if not s_copy.get("step_id"):
                s_copy["step_id"] = f"step_{i + 1}_{datetime.utcnow().strftime('%M%S')}"
            sanitized_plan.append(s_copy)

        dna_anchor = current_metadata.get("mission_dna") or "Audit Only"
        template_id = current_metadata.get("template_id", "TPL-GENERIC")
        reflection = proposal_payload.get("reflection") or proposal_payload.get("rationale",
                                                                                "No tactical rationale provided.")

        return {
            "macro_plan": sanitized_plan,
            "metadata": {
                **current_metadata,
                "handshake_status": "PLAN_READY",
                "dispatch_in_progress": False,
                "law_segment": dna_anchor,
                "wisdom_segment": reflection,
                "template_id": template_id,
                "ingested_at": datetime.utcnow().isoformat()
            }
        }

    @memory_op("memory", "write")
    async def assimilate_intervention(
            self,
            current_plan: List,
            current_context: Dict,
            current_metadata: Dict,
            result_payload: Dict
    ) -> Dict:
        """[SATYA CONSOLIDATION] Merges real-world tool results into Mission State."""
        mission_id = result_payload.get("mission_id", "unknown")
        logger.info(f"⚡ [MEMORY] Assimilating intervention results for mission {mission_id}")

        updated_plan = []
        for step in current_plan:
            new_step = step.copy() if isinstance(step, dict) else {"raw": str(step)}
            if new_step.get("status") == "running" or new_step.get("step_id") == result_payload.get("step_id"):
                new_step["status"] = "completed"
                new_step["result_data"] = result_payload.get("result")
                new_step["completed_at"] = datetime.utcnow().isoformat()
            updated_plan.append(new_step)

        new_context = {**current_context}
        new_context[mission_id] = result_payload

        return {
            "macro_plan": updated_plan,
            "macro_context": new_context,
            "metadata": {
                **current_metadata,
                "dispatch_in_progress": False,
                "last_mission_id": mission_id,
                "last_result_status": result_payload.get("status", "unknown")
            }
        }