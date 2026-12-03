"""
The graph harness: typed access to the platform graph for agents and the orchestrator.

    topology   a workload's place in the dependency graph (Ashtadhyayi owns the entity graph and its ranking):
               TopologyClient.context / blast_radius, the Topology model, target_of(plan_steps)
    guard      read-only Cypher for agents: refuses writes and procedures, bounds the rows

Mission and lesson memory stay with EpisodicManager (get_lessons, get_lessons_about) until phase 3 links lessons to
entities in the graph.
"""
from .guard import ReadOnlyViolation, readonly_cypher
from .topology import Topology, TopologyClient, short, target_of

__all__ = ["Topology", "TopologyClient", "short", "target_of", "readonly_cypher", "ReadOnlyViolation"]
