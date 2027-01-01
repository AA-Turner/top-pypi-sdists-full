"""Linear-time graph compilation independent of any frontend."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Sequence, Set, Tuple

from .domain import ConnectionSpec, SystemModel, thaw_mapping
from .planning import (
    CalculationBlock,
    CalculationPlan,
    CalculationStage,
    OrderConstraint,
    PlanningError,
    TearConnection,
)


@dataclass(frozen=True)
class CompiledSystem:
    model: SystemModel
    component_index: Dict[str, int]
    execution_order: Tuple[str, ...]
    cyclic_components: Tuple[str, ...]
    outgoing: Dict[str, Tuple[str, ...]]
    incoming: Dict[str, Tuple[str, ...]]
    calculation_plan: CalculationPlan

    @property
    def is_acyclic(self) -> bool:
        return not self.cyclic_components


def _priority(model: SystemModel) -> Dict[str, int]:
    priorities = {}
    for component in model.components:
        raw = thaw_mapping(component.metadata).get("calculation_priority", 0)
        try:
            priorities[component.id] = int(raw)
        except (TypeError, ValueError):
            priorities[component.id] = 0
    return priorities


def _strongly_connected_components(
    ids: Sequence[str],
    outgoing: Mapping[str, Sequence[str]],
    incoming: Mapping[str, Sequence[str]],
) -> Tuple[Tuple[str, ...], ...]:
    """Iterative Kosaraju algorithm: O(nodes + connections), no Python recursion."""
    visited: Set[str] = set()
    finish_order: List[str] = []

    for root in ids:
        if root in visited:
            continue
        visited.add(root)
        stack = [(root, 0)]
        while stack:
            node, child_index = stack[-1]
            children = outgoing[node]
            if child_index < len(children):
                child = children[child_index]
                stack[-1] = (node, child_index + 1)
                if child not in visited:
                    visited.add(child)
                    stack.append((child, 0))
            else:
                finish_order.append(node)
                stack.pop()

    assigned: Set[str] = set()
    components: List[Tuple[str, ...]] = []
    position = {component_id: index for index, component_id in enumerate(ids)}
    for root in reversed(finish_order):
        if root in assigned:
            continue
        assigned.add(root)
        members = []
        stack = [root]
        while stack:
            node = stack.pop()
            members.append(node)
            for parent in incoming[node]:
                if parent not in assigned:
                    assigned.add(parent)
                    stack.append(parent)
        members.sort(key=position.__getitem__)
        components.append(tuple(members))
    return tuple(components)


def _select_tears(
    ordered_members: Sequence[str], connections: Sequence[ConnectionSpec]
) -> Tuple[TearConnection, ...]:
    """Open backward internal edges so the remaining block is sequential.

    The component order is stable (model insertion order).  Every retained edge
    then points forward, which guarantees an acyclic inner execution graph.  A
    simple recycle needs one tear; intertwined recycles may need several.
    """
    position = {
        component_id: index for index, component_id in enumerate(ordered_members)
    }
    return tuple(
        TearConnection(connection.source, connection.target)
        for connection in connections
        if connection.source.component_id in position
        and connection.target.component_id in position
        and position[connection.source.component_id]
        >= position[connection.target.component_id]
    )


def _build_plan(
    model: SystemModel,
    ids: Sequence[str],
    outgoing: Mapping[str, Sequence[str]],
    incoming: Mapping[str, Sequence[str]],
    constraints: Tuple[OrderConstraint, ...],
) -> CalculationPlan:
    priorities = _priority(model)
    sccs = _strongly_connected_components(ids, outgoing, incoming)
    component_to_scc = {
        component_id: scc_index
        for scc_index, members in enumerate(sccs)
        for component_id in members
    }
    dag_out: Dict[int, Set[int]] = {index: set() for index in range(len(sccs))}
    dag_in: Dict[int, Set[int]] = {index: set() for index in range(len(sccs))}

    for source in ids:
        source_scc = component_to_scc[source]
        for target in outgoing[source]:
            target_scc = component_to_scc[target]
            if source_scc != target_scc:
                dag_out[source_scc].add(target_scc)
                dag_in[target_scc].add(source_scc)

    known = set(ids)
    for constraint in constraints:
        if constraint.before_component not in known:
            raise PlanningError(
                "Unknown component in order constraint: %r"
                % constraint.before_component
            )
        if constraint.after_component not in known:
            raise PlanningError(
                "Unknown component in order constraint: %r"
                % constraint.after_component
            )
        before = component_to_scc[constraint.before_component]
        after = component_to_scc[constraint.after_component]
        if before != after:
            dag_out[before].add(after)
            dag_in[after].add(before)

    id_position = {component_id: index for index, component_id in enumerate(ids)}
    scc_position = {
        index: min(id_position[member] for member in members)
        for index, members in enumerate(sccs)
    }

    def schedule_key(scc_index: int) -> Tuple[int, int]:
        members = sccs[scc_index]
        return (
            min(priorities[member] for member in members),
            scc_position[scc_index],
        )

    indegree = {index: len(parents) for index, parents in dag_in.items()}
    ready = sorted(
        (index for index, degree in indegree.items() if degree == 0),
        key=schedule_key,
    )
    stages = []
    scheduled = 0
    while ready:
        current = tuple(ready)
        blocks = []
        for scc_index in current:
            members = sccs[scc_index]
            self_loop = any(
                target == members[0] for target in outgoing[members[0]]
            ) if len(members) == 1 else False
            cyclic = len(members) > 1 or self_loop
            blocks.append(
                CalculationBlock(
                    component_ids=members,
                    method="tear_iteration" if cyclic else "single_pass",
                    tear_connections=(
                        _select_tears(members, model.connections)
                        if cyclic else ()
                    ),
                )
            )
        stages.append(CalculationStage(tuple(blocks)))
        scheduled += len(current)
        next_ready = []
        for scc_index in current:
            for target in dag_out[scc_index]:
                indegree[target] -= 1
                if indegree[target] == 0:
                    next_ready.append(target)
        ready = sorted(next_ready, key=schedule_key)

    if scheduled != len(sccs):
        raise PlanningError(
            "Order constraints introduce a cycle between calculation blocks"
        )
    return CalculationPlan(stages=tuple(stages), order_constraints=constraints)


def compile_system(
    model: SystemModel,
    order_constraints: Iterable[OrderConstraint] = (),
) -> CompiledSystem:
    """Validate and compile connectivity and calculation stages in O(N + E)."""
    model.validate()
    constraints = tuple(order_constraints)
    ids = [component.id for component in model.components]
    component_index = {component_id: index for index, component_id in enumerate(ids)}
    outgoing_lists = {component_id: [] for component_id in ids}
    incoming_lists = {component_id: [] for component_id in ids}

    for connection in model.connections:
        source = connection.source.component_id
        target = connection.target.component_id
        outgoing_lists[source].append(target)
        incoming_lists[target].append(source)

    outgoing = {key: tuple(values) for key, values in outgoing_lists.items()}
    incoming = {key: tuple(values) for key, values in incoming_lists.items()}
    plan = _build_plan(model, ids, outgoing, incoming, constraints)
    return CompiledSystem(
        model=model,
        component_index=component_index,
        execution_order=plan.execution_order,
        cyclic_components=plan.cyclic_components,
        outgoing=outgoing,
        incoming=incoming,
        calculation_plan=plan,
    )
