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

class GraphDBClient(SovereignBaseClient):
    """
    Sovereign Graph Database Client.
    Uses the shared Cluster HTTP Well for pooled Neo4j REST operations.
    """

    def __init__(self, shared_client: httpx.AsyncClient) -> None:
        """Initialize with the shared pool from the ServiceContainer."""
        # 1. Standardize on settings endpoints
        super().__init__(
            shared_client=shared_client,
            base_url=settings.endpoints.GRAPH_DB_URL
        )

    # ============================================================================
    # REFACTORED STRIKE METHODS
    # ============================================================================

    async def _execute_write_query(self, query: str, parameters: Dict[str, Any]) -> bool:
        """Execute write query using shared resource logic."""
        # _request handles Tenant-ID, Authorization, and OTel Tracing automatically
        response = await self._request(
            "POST",
            "/execute-cypher-write",
            json={"query": query, "parameters": parameters}
        )
        return response.get("status") == "success"

    async def _execute_read_query(self, query: str, parameters: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Standardized Read strike."""
        response = await self._request(
            "POST",
            "/query-cypher",
            json={"query": query, "parameters": parameters}
        )

        if isinstance(response, dict) and response.get("status") == "success":
            return response.get("results", [])
        return []

    # ... save_mission_dna and get_mission_dna logic remains the same ...

    # ============================================================================
    # CORE HELPER METHODS
    # ============================================================================

    async def initialize_schema_constraints(driver):
        """
        Ensures the Gatekeeper's rules for Community Edition.
        Uses Single-Property Uniqueness as the anchor for the hierarchy.
        """
        constraints = [
            # Root anchors
            "CREATE CONSTRAINT IF NOT EXISTS FOR (t:Tenant) REQUIRE t.id IS UNIQUE",
            "CREATE CONSTRAINT IF NOT EXISTS FOR (m:MissionBlueprint) REQUIRE m.gatekeeper_id IS UNIQUE",
            "CREATE CONSTRAINT IF NOT EXISTS FOR (a:Agent) REQUIRE a.id IS UNIQUE"
        ]
        async with driver.session() as session:
            for query in constraints:
                await session.run(query)
        logger.info("🛡️ Gatekeeper (OS Edition): Basic unique constraints verified.")


    # ============================================================================
    # MISSION DNA MANAGEMENT
    # ============================================================================

    async def save_mission_dna(self, dna: MissionBlueprintDNA, active_agent: Optional[str] = None) -> bool:
        """
        Anchors the MissionBlueprintDNA while establishing the Agent-Mission link.
        Supports the 'Mission Story' (What must be done) and
        the 'Agent Story' (Who is authorized/learning).
        """
        query = """
        // 1. MISSION STORY: MERGE the Blueprint (The Law)
        MERGE (m:MissionBlueprint {template_id: $template_id})
        SET m.mission_category = $mission_category,
            m.brief_summary = $brief_summary,
            m.mission_rationale = $mission_rationale,
            m.target_persona = $target_persona,
            m.auth_level_required = $auth_level_required,
            m.success_criteria = $success_criteria,
            m.safety_constraints = $safety_constraints,
            m.escalation_policy = $escalation_policy,
            m.estimated_blast_radius = $estimated_blast_radius,
            m.execution_timeout_seconds = $execution_timeout_seconds,
            m.briefing_template = $briefing_template,
            m.version = $version,
            m.last_evolved_at = datetime(),
            m.reflection_count = coalesce(m.reflection_count, 0) + $reflection_inc

        // 2. TOPOLOGICAL STORY: Link to the overarching Category
        MERGE (c:MissionCategory {name: $mission_category})
        MERGE (m)-[:BELONGS_TO]->(c)

        // 3. AGENT STORY: Link to the Authorized Specialist
        // This allows the Agent to 'own' its performance history for this DNA
        FOREACH (agent_name IN CASE WHEN $active_agent IS NOT NULL THEN [$active_agent] ELSE [] END |
            MERGE (a:AgentSpecialist {name: agent_name})
            MERGE (a)-[r:AUTHORIZED_FOR]->(m)
            SET r.last_used = datetime()
        )

        RETURN m.template_id as id
        """

        params = {
            "template_id": dna.template_id,
            "mission_category": dna.mission_category,
            "brief_summary": dna.brief_summary,
            "mission_rationale": dna.mission_rationale,
            "target_persona": dna.target_persona,
            "auth_level_required": dna.auth_level_required,
            "success_criteria": _criteria_texts(dna.success_criteria),   # a property holds strings only
            "safety_constraints": dna.safety_constraints,
            "escalation_policy": dna.escalation_policy,
            "estimated_blast_radius": dna.estimated_blast_radius,
            "execution_timeout_seconds": dna.execution_timeout_seconds,
            "briefing_template": dna.briefing_template,
            "version": dna.version,
            "reflection_inc": 1 if dna.reflection_count > 0 else 0,
            "active_agent": active_agent  # 🎯 Connect the 'Who' to the 'What'
        }

        logger.info(f"⚓ Anchoring Dual-Story DNA: {dna.template_id} for Agent: {active_agent}")
        return await self._execute_write_query(query, params)

    # ============================================================================
    # TEMPLATE & DNA RETRIEVAL
    # ============================================================================

    # ============================================================================
    # MISSION DNA / BLUEPRINT RETRIEVAL
    # ============================================================================

    async def get_mission_dna(self, template_id: str) -> Optional[Dict[str, Any]]:
        """
        STRICT RETRIEVAL: Fetches only the Sovereign DNA for a Mission.
        Excludes formatting/schema templates to ensure governance integrity.
        """
        query = """
        MATCH (m:MissionBlueprint {template_id: $template_id})

        // Optional: Pull the Category for context
        OPTIONAL MATCH (m)-[:BELONGS_TO]->(c:MissionCategory)

        RETURN properties(m) as dna, 
               c.name as category,
               m.version as version,
               m.last_evolved_at as last_modified
        """
        try:
            results = await self._execute_read_query(query, {"template_id": template_id})
            # 🎯 FIX: Check if we actually got a result before processing
            if not results:
                logger.warning(f"⚠️ [DNA_FETCH] Unauthorized or missing Mission DNA: {template_id}")
                return None
            result = results[0]
            dna = result["dna"]
            # Enrich with topological data
            dna["category"] = result.get("category")
            dna["version"] = result.get("version")
            logger.info(f"🧬 [DNA_FETCH] Mission Blueprint loaded: {template_id} (v{dna.get('version')})")
            return dna

        except Exception as e:
            logger.error(f"❌ [DNA_FETCH] Critical failure retrieving DNA {template_id}: {e}")
            return None


def _criteria_texts(items):
    """The DNA's success criteria as sentences: a graph property holds strings only (step and evaluator checks are
    objects; guardianhub.agents.success_criteria)."""
    from guardianhub.agents.success_criteria import texts
    return texts(items)
