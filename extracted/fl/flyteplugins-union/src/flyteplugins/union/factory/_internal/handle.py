"""Artifact handles and the mapping queries passed between builds.

A handle is a reference to an artifact with expectations attached: its type and its partition
dimensions. ``factory.source`` returns the handle of an artifact made outside the factory;
``factory.build(...).using(task, **args)`` returns the handle (or handles) of the artifacts one task
call makes. Passing a handle as an argument to another build is what forms the graph.
"""

from __future__ import annotations

import importlib
import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Dict, Literal, Mapping, Optional, get_args

from flyteplugins.union.factory._granularity import DimensionType, TimeRange
from flyteplugins.union.factory._internal.partitions import dimension_type_from_name, dimension_type_name

if TYPE_CHECKING:
    from flyteplugins.union.factory._internal.graph import Build

MappingKind = Literal["identity", "all", "window", "select"]

#: What ``build(kind=...)`` may say an artifact is; the kinds ``flyte.artifacts`` publishes.
ArtifactKind = Literal["model", "data", "generic"]
ARTIFACT_KINDS = get_args(ArtifactKind)

#: How the graph JSON marks an endpoint in a node's ``kind``: the app a ``factory.serve`` step
#: deploys. It is drawn like an artifact, but it is never published to or read from the registry.
ENDPOINT_KIND = "endpoint"

#: Names that become app or trigger names: lowercase letters, digits and '-'.
DNS_LABEL_RE = re.compile(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")


def _type_name(t: Any) -> str:
    """Import path for a value type, so a graph can be reconstructed in another process."""
    if t is None:
        return ""
    if isinstance(t, str):
        return t
    return f"{t.__module__}.{t.__qualname__}"


def _resolve_type(name: str) -> Any:
    if not name:
        return None
    module, _, qual = name.rpartition(".")
    obj: Any = importlib.import_module(module)
    for part in qual.split("."):
        obj = getattr(obj, part)
    return obj


def _partitions_from(raw: Any) -> Dict[str, DimensionType]:
    return {d: dimension_type_from_name(t) for d, t in (raw or [])}


@dataclass(frozen=True)
class ArtifactHandle:
    """A declared artifact: name, scope, value type, and partition dimensions."""

    name: str
    project: Optional[str] = None
    domain: Optional[str] = None
    type: Any = None
    partitions: Mapping[str, DimensionType] = field(default_factory=dict)
    source: bool = False
    kind: Optional[ArtifactKind] = None
    description: str = ""
    #: An app made by ``factory.serve``, not an artifact.
    endpoint: bool = False
    #: The build that makes this artifact. Set by ``build(...).using(...)``; never serialized.
    producer: Optional["Build"] = field(default=None, compare=False, repr=False)
    #: Dimensions are pending the registry: a source declared without ``partitions=`` (its
    #: dimensions and type are read from the registry at deploy), or a built artifact whose
    #: inputs include such a source. Authoring-time only; the deployed graph always carries them.
    registry: bool = field(default=False, compare=False, repr=False)

    @property
    def dims(self) -> list[str]:
        return list(self.partitions)

    # -- mapping queries -------------------------------------------------------------

    def all(self, dim: str) -> "Query":
        """Every observed partition along ``dim`` for the shared values of the other dimensions."""
        self._check_dim(dim)
        return Query(handle=self, kind="all", dim=dim)

    def window(self, **ranges: TimeRange) -> "Query":
        """A trailing window on one time dimension, relative to the consumer's own value."""
        if len(ranges) != 1:
            raise ValueError("window() takes exactly one dimension, e.g. window(date=TimeRange(days=7))")
        ((dim, rng),) = ranges.items()
        self._check_dim(dim)
        if not isinstance(rng, TimeRange):
            raise TypeError("window() values must be factory.TimeRange")
        return Query(handle=self, kind="window", dim=dim, window=rng)

    def select(self, **values: Any) -> "Query":
        """Pin one or more dimensions to fixed values; the rest map by identity."""
        for d in values:
            self._check_dim(d)
        return Query(handle=self, kind="select", pinned={k: str(v) for k, v in values.items()})

    def _check_dim(self, dim: str) -> None:
        if self.registry:
            return  # some dimensions come from the registry at deploy; validated there
        if dim not in self.partitions:
            raise ValueError(f"{self.name} has no partition dimension {dim!r}; declared: {self.dims}")

    # -- serialization ---------------------------------------------------------------

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "project": self.project or "",
            "domain": self.domain or "",
            # An endpoint holds no value; "app" tells a reader what it is.
            "type": "app" if self.endpoint else _type_name(self.type),
            # Ordered list, not a dict: dimension order defines partition keys and must survive
            # sorted JSON and protobuf Struct round-trips.
            "partitions": [[d, dimension_type_name(t)] for d, t in self.partitions.items()],
            "source": self.source,
            "kind": ENDPOINT_KIND if self.endpoint else self.kind or "",
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "ArtifactHandle":
        kind = d.get("kind") or None
        endpoint = kind == ENDPOINT_KIND
        return cls(
            name=d["name"],
            project=d.get("project") or None,
            domain=d.get("domain") or None,
            type=None if endpoint else _resolve_type(d.get("type", "")),
            partitions=_partitions_from(d.get("partitions", [])),
            source=bool(d.get("source", False)),
            kind=None if endpoint else kind,
            description=d.get("description", ""),
            endpoint=endpoint,
        )


@dataclass(frozen=True)
class Query:
    """How a consumer's input maps onto an upstream artifact's partitions."""

    handle: ArtifactHandle
    kind: MappingKind = "identity"
    dim: Optional[str] = None
    window: Optional[TimeRange] = None
    pinned: Mapping[str, str] = field(default_factory=dict)

    @property
    def is_list(self) -> bool:
        return self.kind in ("all", "window")

    def describe(self) -> str:
        if self.kind == "identity":
            return "identity"
        if self.kind == "all":
            return f"all({self.dim})"
        if self.kind == "window":
            assert self.window is not None
            parts = [f"{k}={v}" for k, v in self.window.to_dict().items() if v]
            return f"window({self.dim}: {', '.join(parts)})"
        return "select(" + ", ".join(f"{k}={v}" for k, v in self.pinned.items()) + ")"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "artifact": self.handle.name,
            "kind": self.kind,
            "dim": self.dim or "",
            "window": self.window.to_dict() if self.window else None,
            "pinned": dict(self.pinned),
        }

    @classmethod
    def from_dict(cls, d: Mapping[str, Any], handles: Mapping[str, ArtifactHandle]) -> "Query":
        w = d.get("window")
        return cls(
            handle=handles[d["artifact"]],
            kind=d.get("kind", "identity"),
            dim=d.get("dim") or None,
            window=TimeRange.from_dict(w) if w else None,
            pinned=dict(d.get("pinned", {})),
        )


def _check_dims(dims: Mapping[str, DimensionType]) -> Dict[str, DimensionType]:
    out = dict(dims or {})
    for d, t in out.items():
        dimension_type_name(t)
        if not d.isidentifier():
            raise ValueError(f"Partition dimension {d!r} must be a valid identifier")
    return out
