import json
import re
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional, Literal

from guardianhub import get_logger
from guardianhub.clients import VectorClient, GraphDBClient, ToolRegistryClient
from guardianhub.models import VectorQueryRequest, VectorQueryResponse
from guardianhub.models.builtins.vector_models import VectorQueryResult
from guardianhub.agents.mission_ledger import memory_op  # memory ops as mission steps

logger = get_logger(__name__)


# Why a lesson was recalled, best first (get_ace_lessons)
LESSON_FIT = {1: "same fault", 2: "this mission", 3: "same service", 4: "same kind of mission", 5: "same kind of mission"}
SAME_LESSON = 0.6            # share of words two lessons have in common to be the same one, written twice


def distinct_lessons(rows: List[Dict[str, Any]], limit: int) -> List[Dict[str, Any]]:
    """The first `limit` lessons that say something of their own: runs of one fault write its lesson again and again in
    slightly other words. The better fit, which comes first, is kept."""
    out, seen = [], []
    for row in rows or []:
        words = set(re.findall(r"[a-z][a-z0-9_-]{3,}", str(row.get("content") or "").lower()))
        if any(words and w and len(words & w) / len(words | w) >= SAME_LESSON for w in seen):
            continue
        out.append(row)
        seen.append(words)
        if len(out) >= limit:
            break
    return out


class EpisodicManager:
    """
    🧠 THE SOVEREIGN LIBRARIAN
    Centralized, Tenant-Isolated, and Lineage-Aware Memory Engine.

    Manages the 3 Sanskrit Pillars:
      1. SATYA (Truth)    -> Infrastructure Facts & CI Topology
      2. LEELA (Narrative) -> Episodic History & Vector Recall
      3. DHARMA (Wisdom)  -> Operating Rules & ContextBullets (ACE)
    """

    def __init__(
        self,
        vector_client: VectorClient,
        graph_client: GraphDBClient,
        tool_registry: ToolRegistryClient
    ):
        self.vector_client = vector_client
        self.graph_client = graph_client
        self.tool_registry = tool_registry

    # ============================================================================
    # 1. $SATYA$ (TRUTH): INFRASTRUCTURE FACTS & TOPOLOGY
    # ============================================================================

    @memory_op("episodic", "read")
    async def get_infrastructure_facts(
        self,
        tenant_id: str,
        session_id: str,
        template_id: str,
        lineage_key: Optional[str] = None,
        keywords: Optional[List[str]] = None,
        target_domains: Optional[List[str]] = None,
        cross_template: bool = False
    ) -> List[Dict[str, Any]]:
        """
        [SATYA RETRIEVAL]
        Retrieves topological ground truth facts from Neo4j.
        Supports Lineage-Scoped RAG across templates if lineage_key is provided.
        """
        if not keywords and not target_domains:
            logger.warning(f"⚠️ [SATYA] No keywords or domains provided for facts lookup [{session_id}].")
            return []

        query = """
        MATCH (t:Tenant {id: $tenant_id})
        MATCH (lin:MissionLineage {key: $lineage_key, tenant_id: $tenant_id})
        MATCH (lin)<-[:EVOLVED_FROM]-(m:MissionBlueprint)
        WHERE $cross_template OR m.template_id = $template_id

        MATCH (m)-[:HAS_RECENT_FACT]->(f:InfrastructureFact)
        OPTIONAL MATCH (r:Resource)-[:PROVIDES_ASSERTION]->(f)

        WITH f, r, [kw IN $keywords | toLower(kw)] AS kws, [d IN $domains | toLower(d)] AS ds
        WHERE any(k IN kws WHERE toLower(f.content) CONTAINS k)
           OR any(d IN ds WHERE toLower(r.name) CONTAINS d)

        RETURN DISTINCT {
            resource: coalesce(r.name, "cluster_resource"),
            summary: f.content,
            metrics_json: f.metrics,
            observed_at: toString(f.updated_at)
        } AS fact 
        ORDER BY fact.observed_at DESC 
        LIMIT 15
        """

        params = {
            "tenant_id": tenant_id,
            "lineage_key": lineage_key or f"{tenant_id}-default",
            "template_id": template_id,
            "keywords": keywords or [],
            "domains": target_domains or [],
            "cross_template": cross_template
        }

        try:
            results = await self.graph_client._execute_read_query(query, params)
            enriched_facts = []
            for record in results:
                fact = record.get("fact", {})
                metrics_raw = fact.get("metrics_json")
                if metrics_raw and isinstance(metrics_raw, str):
                    try:
                        fact["metrics"] = json.loads(metrics_raw)
                    except (json.JSONDecodeError, TypeError):
                        fact["metrics"] = {}
                    del fact["metrics_json"]
                enriched_facts.append(fact)

            logger.info(f"📊 [SATYA_LOAD] Retrieved {len(enriched_facts)} infrastructure facts for Session [{session_id}]")
            return enriched_facts
        except Exception as e:
            logger.error(f"❌ [SATYA_LOAD] Retrieval failed for session {session_id}: {e}", exc_info=True)
            return []

    @memory_op("episodic", "read")
    async def get_infrastructure_ground_truth(self, search_term: str, env: str = "production") -> List[Dict[str, Any]]:
        """
        [KURMA TOPOLOGY PROBE]
        Queries ConfigurationItem topology directly from the Neo4j Satya segment.
        """
        clean_term = search_term.replace("'", "").replace('"', "")
        query = """
        MATCH (ci:ConfigurationItem)
        WHERE (ci.name CONTAINS $search OR any(tag IN ci.tags WHERE tag CONTAINS $search))
          AND ci.env = $env
        OPTIONAL MATCH (ci)-[:DEPENDS_ON*1..2]->(dep)
        RETURN ci.name AS name, ci.status AS status, ci.kind AS kind, 
               collect(DISTINCT dep.name) AS impacted_services
        LIMIT 25
        """
        try:
            results = await self.graph_client._execute_read_query(query, {"search": clean_term, "env": env})
            return results or []
        except Exception as e:
            logger.error(f"❌ [SATYA] Topology fetch failed for '{clean_term}': {e}")
            return []

    @memory_op("episodic", "write")
    async def anchor_mission_findings(
        self,
        session_id: str,
        tenant_id: str,
        template_id: str,
        findings: List[Dict[str, Any]],
        source_agent: str = "specialist"
    ) -> bool:
        """
        [SATYA CONSOLIDATION]
        Promotes field discoveries to immutable Graph Facts.
        Binds facts directly to the Pass 0 anchored MissionInstance node.
        """
        if not findings:
            return True

        processed_findings = []
        for f in findings:
            processed_findings.append({
                **f,
                "fact_id": f"F-{template_id}-{f.get('tool_name', 'unknown').replace(' ', '_')}",
                "metrics_json": json.dumps(f.get("metrics", {}))
            })

        query = """
        UNWIND $findings AS finding

        MATCH (t:Tenant {id: $tenant_id})
        MATCH (inst:MissionInstance {session_id: $session_id, tenant_id: $tenant_id})
        MATCH (tpl:MissionBlueprint {template_id: $template_id})

        MERGE (r:Resource {name: finding.tool_name})
        SET r.last_observed = datetime(),
            r.current_status = finding.status

        MERGE (f:InfrastructureFact {fact_id: finding.fact_id})
        SET f.content = finding.factual_summary_text,
            f.metrics = finding.metrics_json,
            f.updated_at = datetime(),
            f.source_agent = $source_agent

        MERGE (inst)-[:DISCOVERED]->(f)
        MERGE (tpl)-[:HAS_RECENT_FACT]->(f)
        MERGE (r)-[:PROVIDES_ASSERTION]->(f)
        MERGE (t)-[:OWNS]->(f)

        RETURN count(f) AS fact_count
        """

        params = {
            "session_id": session_id,
            "tenant_id": tenant_id,
            "template_id": template_id,
            "findings": processed_findings,
            "source_agent": source_agent
        }

        logger.info(f"⚓ [CONSOLIDATOR] Anchoring {len(findings)} facts to MissionInstance [{session_id}]")
        return await self.graph_client._execute_write_query(query, params)

    @memory_op("episodic", "write")
    async def record_resource_discovery(self, session_id: str, tool_results: Dict[str, Any], tenant_id: Optional[str] = None, template_id: str = "TPL-GENERIC"):
        """[COMPATIBILITY ALIAS] Maps legacy record_resource_discovery calls to anchor_mission_findings."""
        from guardianhub.tenancy import current_tenant
        findings = tool_results.get("report", {}).get("detailed_metrics", [])
        return await self.anchor_mission_findings(
            session_id=session_id,
            tenant_id=current_tenant(tenant_id),
            template_id=template_id,
            findings=findings,
            source_agent="legacy_discovery"
        )

    @memory_op("episodic", "write")
    async def upsert_infrastructure_fact(
        self,
        template_id: str,
        resource_name: str,
        fact_content: str,
        metrics: Optional[Dict[str, Any]] = None,
        source_agent: str = "system",
        tenant_id: Optional[str] = None
    ) -> bool:
        """Promotes a single sensory finding into an InfrastructureFact bound to the MissionBlueprint."""
        from guardianhub.tenancy import current_tenant
        tenant_id = current_tenant(tenant_id)
        if not tenant_id:
            logger.warning(f"⚠️ [EPISODIC] fact {resource_name} of {template_id} not recorded: no tenant")
            return False
        fact_id = f"F-{template_id}-{resource_name.replace(' ', '_')}"

        query = """
        MATCH (t:Tenant {id: $tenant_id})
        MATCH (m:MissionBlueprint {template_id: $template_id})

        MERGE (r:Resource {name: $resource_name})
        SET r.last_observed = datetime(),
            r.observed_by = $source_agent

        MERGE (f:InfrastructureFact {fact_id: $fact_id})
        SET f.content = $content,
            f.metrics = $metrics_json,
            f.updated_at = datetime(),
            f.source_agent = $source_agent

        MERGE (r)-[:PROVIDES_ASSERTION]->(f)
        MERGE (m)-[:HAS_RECENT_FACT]->(f)
        MERGE (t)-[:OWNS]->(f)

        RETURN f.fact_id AS id
        """

        params = {
            "tenant_id": tenant_id,
            "template_id": template_id,
            "resource_name": resource_name,
            "fact_id": fact_id,
            "content": fact_content,
            "metrics_json": json.dumps(metrics or {}),
            "source_agent": source_agent
        }

        try:
            return await self.graph_client._execute_write_query(query, params)
        except Exception as e:
            logger.error(f"❌ Failed to promote fact {fact_id}: {e}")
            return False

    # ============================================================================
    # 2. $LEELA$ (NARRATIVE): EPISODIC HISTORY & VECTOR RECALL
    # ============================================================================

    @memory_op("episodic", "write")
    async def record_session_narrative(
        self,
        session_id: str,
        tenant_id: str,
        lineage_key: str,
        results: Dict[str, Any]
    ) -> bool:
        """
        [LEELA COMMIT]
        Updates the Pass 0 MissionInstance node with final AAR narrative details
        and upserts flat, scalar-only vector embeddings into Chroma/Qdrant.
        """
        template_id = results.get("active_template_id") or results.get("template_id", "TPL-GENERIC")
        outcome = str(results.get("status", "completed"))
        summary = results.get("reflection") or results.get("narrative_summary", "Mission completed.")

        query = """
        MATCH (t:Tenant {id: $tenant_id})
        MATCH (inst:MissionInstance {session_id: $session_id, tenant_id: $tenant_id})
        SET inst.outcome = $outcome,
            inst.summary = $summary,
            inst.completed_at = datetime()

        MERGE (e:Episode {episode_id: "EP-" + $session_id})
        SET e.timestamp = datetime(),
            e.outcome = $outcome,
            e.summary = $summary

        MERGE (inst)-[:RECORDED_EPISODE]->(e)
        """

        params = {
            "session_id": session_id,
            "tenant_id": tenant_id,
            "outcome": outcome,
            "summary": summary
        }

        await self.graph_client._execute_write_query(query, params)

        flat_metadata = {
            "session_id": str(session_id),
            "tenant_id": str(tenant_id),
            "lineage_key": str(lineage_key),
            "template_id": str(template_id),
            "outcome": str(outcome),
            "type": "mission_narrative"
        }

        await self.vector_client.upsert_atomic(
            collection="episodes",
            doc_id=f"narrative-{session_id}",
            text=summary,
            metadata=flat_metadata
        )

        logger.info(f"📖 [LEELA_COMMIT] Recorded session narrative for Session [{session_id}]")
        return True

    async def record_episode(self, record: Any) -> bool:
        """
        An after-action record (guardianhub.agents.episode_record.EpisodeRecord) in the graph, next to the vector copy
        the AAR already writes (graph harness phase 4, 2 Dec): one Episode node per run with what it concluded,
        linked to its run (MissionInstance -[:RECORDED_EPISODE]->), its mission line (-[:OF_LINE]-> MissionLineage),
        the component it worked on (-[:ON]-> Entity) and the one its finding blamed (-[:FOUND_CAUSE]-> Entity).
        Agents then traverse from a component to the runs about it and to what they found. Never raises.
        """
        from guardianhub.agents.lessons import entity_key
        from guardianhub.graph.links import entity_params, link_entity_cypher
        f = getattr(record, "finding", None)
        found = bool(f is not None and getattr(f, "found", False))
        target = entity_key(f"{record.namespace}/{record.workload}") if record.namespace and record.workload else None
        cause = entity_key(getattr(f, "anchor", None)) if found else None
        query = (
            """
            MERGE (e:Episode {id: $id})
            SET e.session_id = $session_id, e.agent = $agent, e.tenant_id = $tenant_id, e.lineage_key = $lineage_key,
                e.template_id = $template_id, e.outcome = $outcome, e.success_score = $score, e.found = $found,
                e.cause = $cause, e.location = $location, e.component = $component, e.summary = $summary,
                e.at = $at, e.target = $target_key, e.cause_entity = $cause_key
            WITH e
            OPTIONAL MATCH (inst:MissionInstance {session_id: $session_id})
            FOREACH (_ IN CASE WHEN inst IS NULL THEN [] ELSE [1] END | MERGE (inst)-[:RECORDED_EPISODE]->(e))
            WITH DISTINCT e
            OPTIONAL MATCH (l:MissionLineage {key: $lineage_key}) WHERE l.tenant_id = $tenant_id
            FOREACH (_ IN CASE WHEN l IS NULL THEN [] ELSE [1] END | MERGE (e)-[:OF_LINE]->(l))
            WITH DISTINCT e
            """
            + link_entity_cypher("e", "ON", "target")
            + link_entity_cypher("e", "FOUND_CAUSE", "cause")
            + "RETURN e.id AS id"
        )
        params = {"id": f"EP-{record.session_id}", "session_id": record.session_id, "agent": record.agent,
                  "tenant_id": record.tenant_id, "lineage_key": record.lineage_key,
                  "template_id": record.template_id, "outcome": record.outcome,
                  "score": float(record.success_score or 0.0), "found": found,
                  "cause": (getattr(f, "cause", None) or "")[:600] if found else "",
                  "location": getattr(f, "location", None) if found else None,
                  "component": getattr(f, "component", None) if found else None,
                  "summary": (record.summary or "")[:600], "at": record.at,
                  "target_key": target, "cause_key": cause,
                  **entity_params(target, "target"), **entity_params(cause, "cause")}
        try:
            return bool(await self.graph_client._execute_write_query(query, params))
        except Exception as e:
            logger.warning(f"⚠️ [EPISODE_GRAPH] {record.session_id}: not written: {type(e).__name__}: {e}")
            return False

    @memory_op("episodic", "read")
    async def get_recent_episodes(
            self,
            query_text: str,
            template_id: str,
            lineage_key: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        [LEELA HINDSIGHT RECALL]
        Past episodes of this lineage, most similar first. With a lineage the subset is ranked exactly
        (vector-db /rank): a lineage filter selects a few dozen of ~17k episodes, where Chroma's filtered ANN
        query returned nothing (31 stored AARs of lin:fam:gateway_token_mismatch, 0 recalled on every mission).
        Without a lineage: plain similarity over the tenant's episodes (the old code sent lineage_key=None
        as a filter, which failed and was logged as skipped).
        """
        try:
            if lineage_key:
                response: VectorQueryResponse = await self.vector_client.rank(
                    collection="episodes", query=query_text, where={"lineage_key": lineage_key},
                    top_k=5, limit=500)
            else:
                response = await self.vector_client.query(
                    VectorQueryRequest(query=query_text, collection="episodes", n_results=5))

            # 2. Extract validated results cleanly
            from guardianhub.agents.episode_record import EpisodeRecord
            episodes = []
            if response and response.results:
                for item in response.results:
                    episodes.append({
                        "id": item.id,
                        "document": item.content,
                        "metadata": item.metadata,
                        "score": item.similarity,
                        # the typed episode (episode_record): fields to select on instead of the text
                        "record": EpisodeRecord.from_vector(item.content, item.metadata).model_dump(
                            mode="json", by_alias=True),
                    })

            logger.info(f"📖 [LEELA_LOAD] Harvested {len(episodes)} historical AAR episodes from Vector DB")
            return episodes

        except Exception as e:
            # 🟢 FAIL-SAFE: Log warning & allow RECON activity to complete with Satya & Dharma RAG!
            logger.warning(
                f"⚠️ [LEELA_VECTOR_SKIPPED] Episode vector recall skipped for template [{template_id}]: {e}"
            )
            return []

    @memory_op("episodic", "read")
    async def get_hindsight(self, current_task: str, template_id: Optional[str] = None, lineage_key: Optional[str] = None, tenant_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Cross-references Graph Episodes with MissionInstances under lineage species."""
        from guardianhub.tenancy import current_tenant
        tenant_id = current_tenant(tenant_id)
        if not tenant_id:
            return []
        query = """
        MATCH (inst:MissionInstance {tenant_id: $tenant_id})
        MATCH (inst)-[:INSTANTIATED_FROM]->(tpl:MissionBlueprint)
        WHERE ($template_id IS NULL OR tpl.template_id = $template_id)
        MATCH (inst)-[:RECORDED_EPISODE]->(e:Episode)
        RETURN inst.session_id AS session_id, 
               e.outcome AS past_outcome, 
               e.summary AS advice
        ORDER BY inst.triggered_at DESC 
        LIMIT 3
        """
        try:
            return await self.graph_client._execute_read_query(query, {"task": current_task, "template_id": template_id, "tenant_id": tenant_id})
        except Exception as e:
            logger.error(f"❌ [HINDSIGHT_GRAPH_ERROR] Failed to fetch graph hindsight: {e}")
            return []

    # ============================================================================
    # 3. $DHARMA$ (WISDOM): ACE CONTEXT BULLET GOVERNANCE
    # ============================================================================

    @memory_op("episodic", "write")
    async def merge_context_bullet(self, template_id: str, bullet_data: Dict[str, Any]) -> bool:
        """
        [DHARMA EVOLUTION]
        ACE Curator: Anchors a new Strategic Directive (ContextBullet) to Mission DNA. With an `entity`
        ('namespace/workload') or an `anchor`, the bullet is also linked to that component's Entity
        (-[:ABOUT]->), like a lesson (graph harness phase 4).
        """
        from guardianhub.agents.lessons import entity_key
        from guardianhub.graph.links import entity_params, link_entity_cypher
        bullet_id = bullet_data.get("bullet_id", f"BUL-{uuid.uuid4().hex[:8]}")
        entity = bullet_data.get("entity") or entity_key(bullet_data.get("anchor"))

        query = """
        MERGE (m:MissionBlueprint {template_id: $template_id})
        ON CREATE SET m.created_at = datetime()

        MERGE (b:ContextBullet {bullet_id: $bullet_id})
        ON CREATE SET 
            b.content = $content,
            b.type = $type,
            b.domain = $domain,
            b.keywords = $keywords,
            b.source_curator = $source_curator,
            b.helpful_count = 1,
            b.harmful_count = 0,
            b.created_at = datetime()
        ON MATCH SET
            b.keywords = $keywords,
            b.last_proven_at = datetime()
        SET b.anchor = coalesce($anchor, b.anchor), b.entity = coalesce($entity, b.entity)

        MERGE (m)-[:EVOLVED_STRATEGY]->(b)
        WITH DISTINCT b
        """ + link_entity_cypher("b", "ABOUT", "entity") + """
        RETURN count(b) AS merge_count
        """

        params = {
            **entity_params(entity, "entity"),
            "anchor": bullet_data.get("anchor"),
            "entity": entity,
            "template_id": template_id,
            "bullet_id": bullet_id,
            "content": bullet_data.get("content", ""),
            "type": bullet_data.get("type", "STRATEGY"),
            "domain": bullet_data.get("domain", "Sovereign"),
            "keywords": bullet_data.get("keywords", []),
            "source_curator": bullet_data.get("source_curator", "Specialist-Reflection")
        }

        logger.info(f"🎯 [CURATOR] Anchoring Wisdom [{bullet_id}] to Blueprint [{template_id}]")
        return await self.graph_client._execute_write_query(query, params)

    async def create_lesson_node(self, template_id: str, topic: str, type: str, content: str, related_tool: Optional[str] = None, session_id: Optional[str] = None) -> bool:
        """[COMPATIBILITY ALIAS] Wraps legacy create_lesson_node into merge_context_bullet."""
        bullet_data = {
            "content": content,
            "type": type,
            "domain": topic,
            "keywords": [topic, related_tool] if related_tool else [topic],
            "source_curator": f"Specialist-Session-{session_id or 'unknown'}"
        }
        return await self.merge_context_bullet(template_id=template_id, bullet_data=bullet_data)

    @memory_op("episodic", "write")
    async def update_bullet_scores(
        self,
        bullet_id: str,
        feedback_type: Literal['helpful', 'harmful'],
        weight: float = 1.0
    ) -> bool:
        """Updates utility metrics of a Strategic Directive (ContextBullet)."""
        logger.debug(f"📊 [FEEDBACK] Tuning Wisdom {bullet_id}: {feedback_type} (Weight: {weight})")
        effective_weight = weight if feedback_type == 'helpful' else weight * 2.0

        if feedback_type == 'helpful':
            score_clause = "b.helpful_count = coalesce(b.helpful_count, 0) + $weight"
        elif feedback_type == 'harmful':
            score_clause = "b.harmful_count = coalesce(b.harmful_count, 0) + $weight"
        else:
            logger.warning(f"⚠️ Invalid feedback type: {feedback_type}")
            return False

        query = f"""
        MATCH (b:ContextBullet {{bullet_id: $bullet_id}}) 
        SET {score_clause}, 
            b.last_feedback_at = datetime(),
            b.total_interactions = coalesce(b.total_interactions, 0) + 1
        RETURN b.bullet_id AS id
        """

        params = {"bullet_id": bullet_id, "weight": effective_weight}
        return await self.graph_client._execute_write_query(query, params)

    @memory_op("episodic", "write")
    async def merge_constraint(self, constraint: Dict[str, Any]) -> bool:
        """
        Learning edge (guardianhub.agents.learning): upsert a CONSTRAINT ContextBullet on its blueprint.
        A repeat of the same constraint (same id) bumps hits and evidence; it never re-activates a
        constraint a person has set to rejected, and never promotes a candidate on its own.
        """
        query = """
        MERGE (m:MissionBlueprint {template_id: $template_id})
        ON CREATE SET m.created_at = datetime()
        MERGE (b:ContextBullet {bullet_id: $bullet_id})
        ON CREATE SET
            b.content = $rule, b.type = 'CONSTRAINT', b.kind = $kind, b.status = $status,
            b.tool = $tool, b.source_curator = $source, b.domain = $template_id,
            b.keywords = [$tool], b.helpful_count = 1, b.harmful_count = 0, b.hits = 0,
            b.created_at = datetime()
        SET b.hits = coalesce(b.hits, 0) + 1,
            b.last_evidence = $evidence,
            b.last_proven_at = datetime()
        MERGE (m)-[:EVOLVED_STRATEGY]->(b)
        RETURN b.bullet_id AS id
        """
        import json as _json
        params = {
            "template_id": constraint["template_id"], "bullet_id": constraint["bullet_id"],
            "rule": constraint["rule"], "kind": constraint.get("kind"), "status": constraint.get("status", "candidate"),
            "tool": constraint.get("tool"), "source": constraint.get("source", "check"),
            "evidence": _json.dumps(constraint.get("evidence") or {}, default=str)[:4000],
        }
        try:
            return await self.graph_client._execute_write_query(query, params)
        except Exception as e:
            logger.error(f"❌ [CONSTRAINT] merge failed for {constraint.get('bullet_id')}: {e}")
            return False

    async def merge_lesson(self, lesson: Dict[str, Any]) -> bool:
        """
        guardianhub.agents.lessons: upsert a DIAGNOSIS ContextBullet on its blueprint. A repeat (same id) refreshes
        the text and bumps corroborations (only from a different run: a retry of the same run is not a second
        finding); enough corroborations make a candidate active. A rejected or refuted lesson keeps its status.
        """
        from guardianhub.agents.lessons import (ABOUT_ENTITY_CYPHER, CANDIDATE, CORROBORATIONS_TO_ACTIVATE,
                                                entity_candidates)
        query = """
        MERGE (m:MissionBlueprint {template_id: $template_id})
        ON CREATE SET m.created_at = datetime()
        MERGE (b:ContextBullet {bullet_id: $bullet_id})
        ON CREATE SET
            b.type = $type, b.status = $status, b.domain = $template_id, b.lineage_key = $lineage_key,
            b.fingerprint = $fingerprint, b.fault_location = $fault_location, b.component = $component,
            b.source_curator = $source, b.keywords = [$fault_location, $component],
            b.helpful_count = 0, b.harmful_count = 0, b.corroborations = 0, b.created_at = datetime()
        SET b.corroborations = CASE WHEN b.source_trace = $source_trace THEN coalesce(b.corroborations, 1)
                                    ELSE coalesce(b.corroborations, 0) + 1 END
        SET b.content = $content, b.source_trace = $source_trace, b.last_proven_at = datetime(),
            b.anchor = coalesce($anchor, b.anchor), b.entity = coalesce($entity, b.entity),
            b.cause = coalesce($cause, b.cause),
            b.next_step = coalesce($next_step, b.next_step)
        SET b.status = CASE WHEN b.status IN ['rejected', 'refuted', 'active'] THEN b.status
                            WHEN b.corroborations >= $activate THEN 'active' ELSE b.status END
        MERGE (m)-[:EVOLVED_STRATEGY]->(b)
        WITH b
        """ + ABOUT_ENTITY_CYPHER + """
        RETURN DISTINCT b.bullet_id AS id
        """
        params = {k: lesson.get(k) for k in ("template_id", "bullet_id", "type", "lineage_key", "fingerprint",
                                             "fault_location", "component", "content", "source_trace", "anchor",
                                             "entity", "cause", "next_step")}
        # the lesson is linked to the Entity it is about (graph harness phase 3): any agent can traverse to it
        params.update(entity_candidates(lesson.get("entity")))
        params.update({"status": CANDIDATE, "source": lesson.get("source", "investigation"),
                       "activate": CORROBORATIONS_TO_ACTIVATE})
        try:
            return await self.graph_client._execute_write_query(query, params)
        except Exception as e:
            logger.error(f"❌ [LESSON] merge failed for {lesson.get('bullet_id')}: {e}")
            return False

    async def record_lesson_outcome(self, outcome: Dict[str, Any]) -> bool:
        """
        An approved change was checked afterwards: the latest DIAGNOSIS lesson of this fault (same fingerprint,
        else same blueprint) is scored. Worked: helpful, active. Did not: harmful, refuted once harmful > helpful.
        """
        query = """
        MATCH (b:ContextBullet {type: 'DIAGNOSIS'})
        WHERE ($fingerprint IS NOT NULL AND b.fingerprint = $fingerprint)
           OR ($fingerprint IS NULL AND b.domain = $template_id)
        WITH b ORDER BY b.last_proven_at DESC LIMIT 1
        SET b.helpful_count = coalesce(b.helpful_count, 0) + CASE WHEN $worked THEN 1 ELSE 0 END,
            b.harmful_count = coalesce(b.harmful_count, 0) + CASE WHEN $worked THEN 0 ELSE 1 END,
            b.tried = $note, b.last_outcome_at = datetime()
        SET b.status = CASE WHEN b.status = 'rejected' THEN b.status
                            WHEN $worked THEN 'active'
                            WHEN b.harmful_count > b.helpful_count THEN 'refuted' ELSE b.status END
        RETURN b.bullet_id AS id
        """
        note = f"{outcome.get('action')} {'worked' if outcome.get('worked') else 'did not fix it'}"
        params = {"fingerprint": outcome.get("fingerprint"), "template_id": outcome.get("template_id"),
                  "worked": bool(outcome.get("worked")), "note": note}
        try:
            return await self.graph_client._execute_write_query(query, params)
        except Exception as e:
            logger.error(f"❌ [LESSON] outcome failed for {outcome.get('template_id')}: {e}")
            return False

    @memory_op("episodic", "read")
    async def get_lessons(self, template_id: Optional[str], fingerprint: Optional[str] = None,
                          limit: int = 5, include_candidates: bool = False,
                          lineage_key: Optional[str] = None) -> List[Dict[str, Any]]:
        """ACTIVE lessons for this fault (same fingerprint), its blueprint or (given) its lineage; best first.
        include_candidates: also lessons seen once (status 'candidate'), after the active ones: for a run to verify,
        never for planning (guardianhub.agents.fault_memory)."""
        from guardianhub.agents.lessons import READ_TYPES
        query = """
        MATCH (b:ContextBullet)
        WHERE b.type IN $types AND coalesce(b.status, 'candidate') IN $statuses
          AND (($fingerprint IS NOT NULL AND b.fingerprint = $fingerprint)
               OR ($lineage_key IS NOT NULL AND b.lineage_key = $lineage_key)
               OR (:MissionBlueprint {template_id: $template_id})-[:EVOLVED_STRATEGY]->(b))
        WITH b, coalesce(b.helpful_count, 0) - coalesce(b.harmful_count, 0) AS net
        RETURN b.bullet_id AS bullet_id, b.content AS content, b.type AS type, b.tried AS tried,
               coalesce(b.status, 'candidate') AS status, b.fault_location AS fault_location,
               b.component AS component, b.anchor AS anchor, b.cause AS cause, b.next_step AS next_step,
               coalesce(b.helpful_count, 0) AS helpful, coalesce(b.harmful_count, 0) AS harmful,
               coalesce(b.corroborations, 0) AS corroborations, b.source_trace AS source_trace
        ORDER BY (coalesce(b.status, 'candidate') = 'active') DESC, (b.fingerprint = $fingerprint) DESC,
                 net DESC, b.last_proven_at DESC
        LIMIT $limit
        """
        statuses = ["active", "candidate"] if include_candidates else ["active"]
        try:
            return await self.graph_client._execute_read_query(
                query, {"types": READ_TYPES, "template_id": template_id, "fingerprint": fingerprint, "limit": limit,
                        "statuses": statuses, "lineage_key": lineage_key})
        except Exception as e:
            logger.error(f"❌ [LESSON] read failed for {template_id}: {e}")
            return []

    @memory_op("episodic", "read")
    async def get_lessons_about(self, entities: List[str], exclude_lineage: Optional[str] = None, limit: int = 4,
                                include_candidates: bool = True) -> List[Dict[str, Any]]:
        """Lessons about these entities ('namespace/workload', lessons.entity_key) learned by OTHER mission lines,
        whichever agent ran them: confirmed first, then most corroborated. Anchors name an entity several ways
        (Service, workload, pod, setting), so the namespaces narrow the read and entity_key decides."""
        from guardianhub.agents.lessons import READ_TYPES, entity_key
        wanted = {e for e in (entities or []) if e}
        if not wanted:
            return []
        query = """
        MATCH (b:ContextBullet)
        WHERE b.type IN $types AND coalesce(b.status, 'candidate') IN $statuses AND b.anchor IS NOT NULL
          AND any(ns IN $namespaces WHERE toLower(b.anchor) STARTS WITH ns + '/')
          AND ($exclude IS NULL OR coalesce(b.lineage_key, '') <> $exclude)
        RETURN b.bullet_id AS bullet_id, b.content AS content, b.type AS type, b.tried AS tried,
               coalesce(b.status, 'candidate') AS status, b.fault_location AS fault_location,
               b.component AS component, b.anchor AS anchor, b.entity AS entity, b.lineage_key AS lineage_key,
               b.cause AS cause, b.next_step AS next_step,
               coalesce(b.helpful_count, 0) AS helpful, coalesce(b.harmful_count, 0) AS harmful,
               coalesce(b.corroborations, 0) AS corroborations, b.source_trace AS source_trace
        ORDER BY (coalesce(b.status, 'candidate') = 'active') DESC, coalesce(b.corroborations, 0) DESC,
                 b.last_proven_at DESC
        LIMIT 200
        """
        try:
            rows = await self.graph_client._execute_read_query(query, {
                "types": READ_TYPES, "statuses": ["active", "candidate"] if include_candidates else ["active"],
                "namespaces": sorted({e.split("/", 1)[0] for e in wanted}), "exclude": exclude_lineage})
        except Exception as e:
            logger.error(f"❌ [LESSON] related read failed for {sorted(wanted)}: {e}")
            return []
        return [r for r in rows if (r.get("entity") or entity_key(r.get("anchor"))) in wanted][:limit]

    @memory_op("episodic", "read")
    async def get_active_constraints(self, template_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """ACTIVE constraints for a blueprint, best first (net utility, decayed by age like directives)."""
        query = """
        MATCH (m:MissionBlueprint {template_id: $template_id})-[:EVOLVED_STRATEGY]->(b:ContextBullet)
        WHERE b.type = 'CONSTRAINT' AND coalesce(b.status, 'candidate') = 'active'
        WITH b,
             (coalesce(b.helpful_count, 0) - (coalesce(b.harmful_count, 0) * 2.0)) AS net_utility,
             toFloat(duration.between(coalesce(b.created_at, datetime()), datetime()).days) AS days_old
        WITH b, net_utility / (1.0 + (days_old / 45.0)) AS score
        WHERE score > 0
        RETURN b.bullet_id AS id, b.content AS rule, b.tool AS tool, b.kind AS kind, score
        ORDER BY score DESC
        LIMIT $limit
        """
        try:
            rows = await self.graph_client._execute_read_query(query, {"template_id": template_id, "limit": limit})
            return [{"bullet_id": r["id"], "rule": r["rule"], "tool": r.get("tool"), "kind": r.get("kind"),
                     "status": "active", "score": round(float(r.get("score") or 0), 2)} for r in rows]
        except Exception as e:
            logger.error(f"❌ [CONSTRAINT] load failed for blueprint [{template_id}]: {e}")
            return []

    @memory_op("episodic", "read")
    async def get_top_directives_for_mission(
        self,
        template_id: str,
        user_persona: str,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Harvests the most effective tactical directives anchored to a Mission Blueprint."""
        query = """
        MATCH (m:MissionBlueprint {template_id: $template_id})-[:EVOLVED_STRATEGY]->(b:ContextBullet)

        WITH b,
             (coalesce(b.helpful_count, 0) - (coalesce(b.harmful_count, 0) * 2.0)) AS net_utility,
             CASE WHEN b.target_persona = $user_persona THEN 1.5 ELSE 1.0 END AS persona_weight,
             toFloat(duration.between(coalesce(b.created_at, datetime()), datetime()).days) AS days_old

        WITH b, (net_utility * persona_weight) / (1.0 + (days_old / 45.0)) AS wisdom_score

        RETURN properties(b) AS directive, wisdom_score
        ORDER BY wisdom_score DESC
        LIMIT $limit
        """

        try:
            results = await self.graph_client._execute_read_query(
                query,
                {"template_id": template_id, "user_persona": user_persona, "limit": limit}
            )

            directives = []
            for rec in results:
                d = rec["directive"]
                directives.append({
                    "id": d["bullet_id"],
                    "content": d["content"],
                    "type": d.get("type", "STRATEGY"),
                    "domain": d.get("domain", "Sovereign"),
                    "score": round(rec["wisdom_score"], 2)
                })

            logger.info(f"🧠 [WISDOM_FETCH] Loaded {len(directives)} directives for Blueprint [{template_id}]")
            return directives
        except Exception as e:
            logger.error(f"❌ [WISDOM_FETCH] Failed to harvest directives for [{template_id}]: {e}")
            return []

    @memory_op("episodic", "read")
    async def get_ace_lessons(self, tenant_id: str, template_id: Optional[str] = None, lineage_key: Optional[str] = None,
                              fingerprint: Optional[str] = None, entities: Optional[List[str]] = None,
                              limit: int = 10) -> List[Dict[str, Any]]:
        """A tenant's lessons that fit this mission, best fit first; none when none fits. Each says why (`fit`): the same
        fault (fingerprint), this mission's blueprint and thing (`entities`, 'namespace/workload' or any anchor entity_key
        can read), the same thing, or its blueprint or lineage. Lessons proven wrong or rejected are left out, and so are
        those about another thing when this mission's is known: a blueprint can be shared by unrelated faults (a mission
        about postgres-db was given nine about other services as "this mission", testing3, 26 Dec) and by every client.
        Repeats are given once (distinct_lessons).

        It used to match any lesson containing any keyword of the mission: with "find cause" and "close issue" among
        them, a page blocked by Cloudflare was given ten lessons about Langfuse, k3s and Redis, and the same few went to
        40-73 missions a week (testing3, 26 Dec 2026).

        All tenants' lessons are in one graph and a lesson does not carry its tenant, its blueprint does.
        """
        from guardianhub.agents.lessons import ACTIVE, CANDIDATE, entity_key
        about = sorted({key for key in map(entity_key, entities or []) if key})
        if not tenant_id or not (template_id or lineage_key or fingerprint or about):
            return []
        cypher_query = """
        MATCH (own:MissionBlueprint {tenant_id: $tenant_id})-[:EVOLVED_STRATEGY]->(b:ContextBullet)
        WHERE coalesce(b.status, $candidate) IN [$active, $candidate]
        WITH b, collect(own.template_id) AS templates
        WITH b, CASE WHEN $fingerprint IS NOT NULL AND b.fingerprint = $fingerprint THEN 1
                     WHEN $template_id IS NOT NULL AND $template_id IN templates
                          AND b.entity IN $entities THEN 2
                     WHEN b.entity IN $entities THEN 3
                     WHEN b.entity IS NOT NULL AND size($entities) > 0 THEN NULL
                     WHEN $template_id IS NOT NULL AND $template_id IN templates THEN 4
                     WHEN $lineage_key IS NOT NULL AND b.lineage_key = $lineage_key THEN 5 END AS rank
        WHERE rank IS NOT NULL
        RETURN b.bullet_id AS id, b.content AS content, b.type AS type, b.domain AS domain,
               coalesce(b.status, $candidate) AS status, rank
        ORDER BY rank, (coalesce(b.status, $candidate) = $active) DESC,
                 coalesce(b.helpful_count, 0) - coalesce(b.harmful_count, 0) DESC,
                 coalesce(b.corroborations, 0) DESC, b.bullet_id
        LIMIT $limit
        """
        try:
            rows = await self.graph_client._execute_read_query(cypher_query, {
                "tenant_id": tenant_id, "template_id": template_id, "lineage_key": lineage_key,
                "fingerprint": fingerprint, "entities": about, "limit": limit * 4, "active": ACTIVE, "candidate": CANDIDATE})
            return [{**{k: v for k, v in r.items() if k != "rank"}, "fit": LESSON_FIT[r["rank"]]}
                    for r in distinct_lessons(rows, limit)]
        except Exception as e:
            logger.error(f"❌ [DHARMA] Lesson fetch failed: {e}")
            return []

    @memory_op("episodic", "read")
    async def get_bullets_by_id(self, bullet_ids: List[str]) -> List[Dict[str, Any]]:
        """Retrieves detailed metadata and trust factors for specific wisdom bullet IDs."""
        if not bullet_ids:
            return []

        query = """
        MATCH (b:ContextBullet)
        WHERE b.bullet_id IN $bullet_ids
        OPTIONAL MATCH (m:MissionBlueprint)-[r:EVOLVED_STRATEGY]->(b)

        RETURN properties(b) AS properties, 
               count(m) AS trust_factor,
               labels(b) AS labels
        """

        try:
            results = await self.graph_client._execute_read_query(query, {"bullet_ids": bullet_ids})
            enriched_bullets = []
            for rec in results:
                bullet = rec["properties"]
                bullet["trust_factor"] = rec["trust_factor"]
                bullet["is_ace_bullet"] = "ContextBullet" in rec["labels"]
                enriched_bullets.append(bullet)

            logger.debug(f"📊 [WISDOM_LOAD] Rehydrated {len(enriched_bullets)} bullets from ID list.")
            return enriched_bullets
        except Exception as e:
            logger.error(f"❌ [WISDOM_LOAD] Failed to retrieve wisdom lineage: {e}")
            return []