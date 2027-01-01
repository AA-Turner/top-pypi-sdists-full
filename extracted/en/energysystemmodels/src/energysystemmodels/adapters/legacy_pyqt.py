"""Read existing PyqtSimulator JSON without importing PyQt.

This compatibility layer lets the current editor and JSON corpus coexist with
the new backend contracts during the migration.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Tuple, Union

from ..domain import (
    BoundaryCondition,
    ComponentSpec,
    ConnectionSpec,
    PortRef,
    SystemModel,
    freeze_mapping,
)
from ..planning import OrderConstraint


LEGACY_OPCODE_TYPES = {
    10: "boundary.source",
    30: "boundary.sink",
    260: "hydraulic.pump",
    520: "hydraulic.ta_valve",
    530: "hydraulic.straight_pipe",
    540: "hydraulic.curved_bend",
    962: "hydraulic.coil",
    550: "hydraulic.edged_bend",
    560: "hydraulic.sudden_contraction",
    570: "hydraulic.sudden_expansion",
    580: "hydraulic.converging_tee",
    590: "hydraulic.diverging_tee",
    977: "hydraulic.manifold",      # distributeur / collecteur (10/11/2026)
    943: "hydraulic.gradual_expansion",
    944: "hydraulic.gradual_contraction",
    945: "hydraulic.dp_regulator",
    # Aeraulique (boucle 2026-09-14) : reseau air, memes solveurs
    600: "aeraulic.straight_pipe",
    946: "aeraulic.bend",
    947: "aeraulic.tee",
    948: "aeraulic.damper",
    949: "aeraulic.filter",
    # Singularites deployees le 2026-09-14 (audit de parite : 10 modeles sans
    # noeud). 950-956 cote eau, 957-959 cote air ; 959 (effet de systeme) est
    # AUTONOME : il degrade la courbe du ventilateur, il n'est pas une branche.
    950: "hydraulic.entrance_shaft",
    951: "hydraulic.ergun_packed_bed",
    952: "hydraulic.free_discharge",
    953: "hydraulic.movable_flap",
    954: "hydraulic.rect_butterfly_valve",
    955: "hydraulic.screen_grid",
    956: "hydraulic.thick_grid_plate",
    957: "aeraulic.iris_damper",
    958: "aeraulic.obstruction",
    959: "aeraulic.fan_system_effect",
    # Robinetterie (crash-test reseau d'usine 2026-09-24) : ces noeuds
    # existaient dans l'IHM mais restaient `legacy.opcode.93x`, et le solveur
    # nodal refusait TOUTE scene qui en contenait une.
    932: "hydraulic.orifice",
    933: "hydraulic.general_valve",
    934: "hydraulic.check_valve",
    935: "hydraulic.globe_valve",
    936: "hydraulic.gate_valve",
    937: "hydraulic.ball_valve",
    938: "hydraulic.butterfly_valve",
    430: "hydraulic.valve_3way",
    963: "hydraulic.tank",
    # Equipements d'EPANET, solveur nodal seulement (2026-11-09)
    966: "hydraulic.prv",
    967: "hydraulic.psv",
    968: "hydraulic.fcv",
    969: "hydraulic.pbv",
    970: "hydraulic.gpv",
    971: "hydraulic.emitter",
    978: "hydraulic.thermal_load",  # charge thermique (12/11/2026)
    670: "instrument.sensor",
}


@dataclass(frozen=True)
class LegacyScene:
    model: SystemModel
    layout: Tuple[Tuple[str, Tuple[float, float, float, bool]], ...]
    scene_id: str
    raw_schema_version: str = "pyqtsimulator-v1"
    order_constraints: Tuple[OrderConstraint, ...] = ()


def _component_type(node: Mapping[str, Any]) -> str:
    opcode = int(node.get("op_code", -1))
    return LEGACY_OPCODE_TYPES.get(opcode, "legacy.opcode.%s" % opcode)


def _port_name(direction: str, socket: Mapping[str, Any]) -> str:
    return "%s_%d" % (direction, int(socket.get("index", 0)))


def legacy_scene_to_model(data: Mapping[str, Any]) -> LegacyScene:
    nodes = tuple(data.get("nodes") or ())
    socket_refs: Dict[Any, PortRef] = {}
    socket_types: Dict[Any, Any] = {}
    socket_directions: Dict[Any, str] = {}
    components = []
    layout = []
    boundaries = []

    for node in nodes:
        component_id = str(node["id"])
        opcode = int(node.get("op_code", -1))
        content = dict(node.get("content") or {})
        components.append(
            ComponentSpec.create(
                component_id=component_id,
                component_type=_component_type(node),
                parameters=content,
                metadata={
                    "legacy_op_code": opcode,
                    "title": str(node.get("title") or ""),
                },
            )
        )
        layout.append(
            (
                component_id,
                (
                    float(node.get("pos_x", 0.0)),
                    float(node.get("pos_y", 0.0)),
                    float(node.get("rotation", 0.0)),
                    bool(node.get("mirror", False)),
                ),
            )
        )
        for socket in node.get("inputs") or ():
            socket_refs[socket["id"]] = PortRef(
                component_id, _port_name("input", socket)
            )
            socket_types[socket["id"]] = socket.get("socket_type")
            socket_directions[socket["id"]] = "input"
        for socket in node.get("outputs") or ():
            socket_refs[socket["id"]] = PortRef(
                component_id, _port_name("output", socket)
            )
            socket_types[socket["id"]] = socket.get("socket_type")
            socket_directions[socket["id"]] = "output"

        if opcode == 10:
            output = PortRef(component_id, "output_0")
            if content.get("choice_boundary") == "Débit imposé":
                boundaries.append(
                    BoundaryCondition(
                        target=output,
                        variable="volume_flow",
                        value=content.get("f"),
                        unit=str(content.get("choice_flow_unit") or ""),
                    )
                )
            boundaries.append(
                BoundaryCondition(
                    target=output,
                    variable="pressure",
                    value=content.get("p"),
                    unit="bar",
                )
            )
        elif opcode == 30:
            boundaries.append(
                BoundaryCondition(
                    target=PortRef(component_id, "input_0"),
                    variable="pressure",
                    value=content.get("pimp"),
                    unit="bar",
                )
            )

    connections = []
    for edge in data.get("edges") or ():
        if (
            socket_types.get(edge.get("start")) == 5
            or socket_types.get(edge.get("end")) == 5
        ):
            # Signal-bus links carry control information, not material flow.
            # They must not become hydraulic dependencies.
            continue
        start_id = edge.get("start")
        end_id = edge.get("end")
        # NodeEditor preserves the direction in which the user dragged the
        # edge. A connection may therefore be serialized input -> output.
        # Domain connections are always normalized output -> input.
        if (
            socket_directions.get(start_id) == "input"
            and socket_directions.get(end_id) == "output"
        ):
            start_id, end_id = end_id, start_id
        start = socket_refs.get(start_id)
        end = socket_refs.get(end_id)
        if start is None or end is None:
            raise ValueError("Edge %r references an unknown socket" % edge.get("id"))
        connections.append(
            ConnectionSpec(
                source=start,
                target=end,
                metadata=freeze_mapping(
                    {
                        "legacy_edge_id": str(edge.get("id")),
                        "edge_type": edge.get("edge_type"),
                    }
                ),
            )
        )

    # A curve-driven pump makes the upstream source flow an unknown, even when
    # the legacy UI still says "Débit imposé". In that configuration the saved
    # source value is only the initial estimate. Normalize this physical rule
    # in the frontend-independent model so every backend behaves identically.
    adjacency: Dict[str, set] = {}
    for connection in connections:
        adjacency.setdefault(connection.source.component_id, set()).add(
            connection.target.component_id
        )
    by_id = {component.id: component for component in components}
    curve_pumps = {
        component.id
        for component in components
        if component.type == "hydraulic.pump"
        and "impos" not in str(
            component.parameter_dict().get("choice_mode", "")
        ).lower()
    }

    def reaches_curve_pump(source_id: str) -> bool:
        pending = list(adjacency.get(source_id, ()))
        visited = {source_id}
        while pending:
            component_id = pending.pop()
            if component_id in visited:
                continue
            visited.add(component_id)
            if component_id in curve_pumps:
                return True
            pending.extend(adjacency.get(component_id, ()))
        return False

    pump_driven_sources = {
        component.id
        for component in components
        if component.type == "boundary.source"
        and reaches_curve_pump(component.id)
    }
    if pump_driven_sources:
        normalized = []
        for component in components:
            if component.id not in pump_driven_sources:
                normalized.append(component)
                continue
            parameters = component.parameter_dict()
            parameters["choice_boundary"] = "Pression imposée"
            metadata = dict(component.metadata)
            metadata["flow_value_role"] = "initial_guess"
            normalized.append(ComponentSpec.create(
                component.id,
                component.type,
                parameters,
                metadata,
            ))
        components = normalized
        boundaries = [
            boundary for boundary in boundaries
            if not (
                boundary.target.component_id in pump_driven_sources
                and boundary.variable == "volume_flow"
            )
        ]

    model = SystemModel.create(
        components=components,
        connections=connections,
        boundary_conditions=boundaries,
        metadata={
            "source_format": "pyqtsimulator-v1",
            "legacy_scene_id": str(data.get("id") or ""),
        },
    )
    order_constraints = tuple(
        OrderConstraint(
            before_component=str(item["before"]),
            after_component=str(item["after"]),
            reason=str(item.get("reason") or "legacy_scene"),
        )
        for item in (data.get("calculation_order") or ())
    )
    return LegacyScene(
        model=model,
        layout=tuple(layout),
        scene_id=str(data.get("id") or ""),
        order_constraints=order_constraints,
    )


def load_legacy_scene(
    source: Union[str, Path, Mapping[str, Any]]
) -> LegacyScene:
    if isinstance(source, Mapping):
        data = source
    else:
        with Path(source).open("r", encoding="utf-8") as stream:
            data = json.load(stream)
    return legacy_scene_to_model(data)
