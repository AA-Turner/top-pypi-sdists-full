"""
Linking memory to the dependency graph (graph harness): a lesson, an episode or anything else that is about a
component points at its Entity node, so agents traverse from a component to what was learned about it.

An entity key is 'namespace/workload' (guardianhub.agents.lessons.entity_key). The graph names the same thing as its
Service ('ns/w', 'ns/w-service'), its workload node ('ns/deployment:w' ...) or a Service whose `workloads` lists it
('Deployment/w'). entity_params() gives the candidates as Cypher parameters, link_entity_cypher() the clause that
MERGEs the relationship to every Entity that matches (none: nothing is written).
"""
from __future__ import annotations

from typing import Any, Dict, Optional


def entity_params(key: Optional[str], prefix: str = "entity") -> Dict[str, Any]:
    """{<prefix>_ns, <prefix>_name, <prefix>_nodes} for an entity key; all empty for none."""
    if not key or "/" not in key:
        return {f"{prefix}_ns": None, f"{prefix}_name": None, f"{prefix}_nodes": []}
    ns, name = key.split("/", 1)
    return {f"{prefix}_ns": ns, f"{prefix}_name": name,
            f"{prefix}_nodes": [f"{ns}/{name}", f"{ns}/{name}-service", f"{ns}/{name}-svc"]
                               + [f"{ns}/{kind}:{name}" for kind in ("deployment", "statefulset", "daemonset")]}


def link_entity_cypher(var: str, rel: str, prefix: str = "entity", carry: bool = True) -> str:
    """Cypher linking node `var` -[:rel]-> each Entity matching the <prefix>_* parameters. With `carry`, it ends
    with WITH DISTINCT <var>, so further clauses can follow."""
    e = f"_{prefix}_e"
    return (f"OPTIONAL MATCH ({e}:Entity) WHERE ${prefix}_ns IS NOT NULL AND {e}.namespace = ${prefix}_ns\n"
            f"  AND ({e}.node IN ${prefix}_nodes OR any(w IN coalesce({e}.workloads, []) "
            f"WHERE split(w, '/')[-1] = ${prefix}_name))\n"
            f"FOREACH (_ IN CASE WHEN {e} IS NULL THEN [] ELSE [1] END | MERGE ({var})-[:{rel}]->({e}))\n"
            + (f"WITH DISTINCT {var}\n" if carry else ""))
