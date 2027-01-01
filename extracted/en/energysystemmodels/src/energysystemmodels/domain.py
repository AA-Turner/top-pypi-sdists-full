"""Immutable, serializable domain contracts.

Only standard-library types are used so models can cross a process boundary
without importing Qt or a numerical backend.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, Mapping, Optional, Tuple


SCHEMA_NAME = "energysystemmodels.system"
SCHEMA_VERSION = "1.0"
KeyValues = Tuple[Tuple[str, Any], ...]


def freeze_mapping(values: Optional[Mapping[str, Any]] = None) -> KeyValues:
    """Return a deterministic, pickle-friendly immutable mapping."""
    if not values:
        return ()
    return tuple(sorted((str(key), value) for key, value in values.items()))


def thaw_mapping(values: KeyValues) -> Dict[str, Any]:
    return {key: value for key, value in values}


@dataclass(frozen=True)
class PortRef:
    component_id: str
    port: str

    def to_dict(self) -> Dict[str, str]:
        return {"component_id": self.component_id, "port": self.port}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "PortRef":
        return cls(component_id=str(data["component_id"]), port=str(data["port"]))


@dataclass(frozen=True)
class ComponentSpec:
    id: str
    type: str
    parameters: KeyValues = ()
    metadata: KeyValues = ()

    @classmethod
    def create(
        cls,
        component_id: str,
        component_type: str,
        parameters: Optional[Mapping[str, Any]] = None,
        metadata: Optional[Mapping[str, Any]] = None,
    ) -> "ComponentSpec":
        return cls(
            id=str(component_id),
            type=str(component_type),
            parameters=freeze_mapping(parameters),
            metadata=freeze_mapping(metadata),
        )

    def parameter_dict(self) -> Dict[str, Any]:
        return thaw_mapping(self.parameters)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type,
            "parameters": self.parameter_dict(),
            "metadata": thaw_mapping(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ComponentSpec":
        return cls.create(
            component_id=str(data["id"]),
            component_type=str(data["type"]),
            parameters=data.get("parameters") or {},
            metadata=data.get("metadata") or {},
        )


@dataclass(frozen=True)
class ConnectionSpec:
    source: PortRef
    target: PortRef
    metadata: KeyValues = ()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source": self.source.to_dict(),
            "target": self.target.to_dict(),
            "metadata": thaw_mapping(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ConnectionSpec":
        return cls(
            source=PortRef.from_dict(data["source"]),
            target=PortRef.from_dict(data["target"]),
            metadata=freeze_mapping(data.get("metadata") or {}),
        )


@dataclass(frozen=True)
class BoundaryCondition:
    """Condition aux limites DÉCLARÉE. Le solveur nodal lit les pressions et
    débits imposés dans les paramètres des bornes (``p``, ``pimp``, ``f``) :
    pour changer un calcul, modifier le paramètre. Une condition qui le
    contredit est signalée dans ``diagnostics['warnings']`` (VB85)."""

    target: PortRef
    variable: str
    value: Any
    unit: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target": self.target.to_dict(),
            "variable": self.variable,
            "value": self.value,
            "unit": self.unit,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BoundaryCondition":
        return cls(
            target=PortRef.from_dict(data["target"]),
            variable=str(data["variable"]),
            value=data.get("value"),
            unit=str(data.get("unit") or ""),
        )


@dataclass(frozen=True)
class SystemModel:
    components: Tuple[ComponentSpec, ...]
    connections: Tuple[ConnectionSpec, ...]
    boundary_conditions: Tuple[BoundaryCondition, ...] = ()
    metadata: KeyValues = ()
    schema: str = SCHEMA_NAME
    schema_version: str = SCHEMA_VERSION

    @classmethod
    def create(
        cls,
        components: Iterable[ComponentSpec],
        connections: Iterable[ConnectionSpec],
        boundary_conditions: Iterable[BoundaryCondition] = (),
        metadata: Optional[Mapping[str, Any]] = None,
    ) -> "SystemModel":
        model = cls(
            components=tuple(components),
            connections=tuple(connections),
            boundary_conditions=tuple(boundary_conditions),
            metadata=freeze_mapping(metadata),
        )
        model.validate()
        return model

    def component_map(self) -> Dict[str, ComponentSpec]:
        return {component.id: component for component in self.components}

    def validate(self) -> None:
        ids = [component.id for component in self.components]
        if len(ids) != len(set(ids)):
            raise ValueError("Component ids must be unique")
        known = set(ids)
        for connection in self.connections:
            for endpoint in (connection.source, connection.target):
                if endpoint.component_id not in known:
                    raise ValueError(
                        "Connection references unknown component %r"
                        % endpoint.component_id
                    )
        for condition in self.boundary_conditions:
            if condition.target.component_id not in known:
                raise ValueError(
                    "Boundary condition references unknown component %r"
                    % condition.target.component_id
                )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema": self.schema,
            "schema_version": self.schema_version,
            "components": [component.to_dict() for component in self.components],
            "connections": [connection.to_dict() for connection in self.connections],
            "boundary_conditions": [
                condition.to_dict() for condition in self.boundary_conditions
            ],
            "metadata": thaw_mapping(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SystemModel":
        schema = str(data.get("schema") or SCHEMA_NAME)
        version = str(data.get("schema_version") or SCHEMA_VERSION)
        if schema != SCHEMA_NAME:
            raise ValueError("Unsupported model schema %r" % schema)
        if version != SCHEMA_VERSION:
            raise ValueError("Unsupported schema version %r" % version)
        model = cls(
            components=tuple(
                ComponentSpec.from_dict(item) for item in data.get("components", ())
            ),
            connections=tuple(
                ConnectionSpec.from_dict(item) for item in data.get("connections", ())
            ),
            boundary_conditions=tuple(
                BoundaryCondition.from_dict(item)
                for item in data.get("boundary_conditions", ())
            ),
            metadata=freeze_mapping(data.get("metadata") or {}),
            schema=schema,
            schema_version=version,
        )
        model.validate()
        return model
