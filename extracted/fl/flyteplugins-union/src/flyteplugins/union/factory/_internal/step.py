"""The base of ``factory.build(...)`` and ``factory.serve(...)``: a step binds named inputs to what it makes.

A step names what it makes first, then ``.using(target, **inputs)`` binds the target (a task or an
app) and its inputs. Both kinds bind inputs the same way: a handle reads that artifact at the same
partition, an endpoint cannot be read, the outputs' dimensions follow from the inputs, and one
handle comes back per output. Each kind adds what it accepts and what the target is.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Dict, List, Mapping, Sequence

from flyteplugins.union.factory._granularity import DimensionType
from flyteplugins.union.factory._internal.handle import ArtifactHandle, Query
from flyteplugins.union.factory._internal.partitions import dimension_type_name

if TYPE_CHECKING:
    from flyteplugins.union.factory._internal.graph import Build


def infer_partitions(inputs: Mapping[str, Any]) -> Dict[str, DimensionType]:
    """The dimensions a step's outputs get from its artifact inputs.

    A bare handle and ``window`` keep the upstream dimensions. ``all(dim)`` drops ``dim``
    and ``select(...)`` drops the pinned dimensions. Dimensions are ordered by first appearance.
    """
    out: Dict[str, DimensionType] = {}
    for param, v in inputs.items():
        if not isinstance(v, Query):
            continue
        for d, t in v.handle.partitions.items():
            if (v.kind == "all" and d == v.dim) or d in v.pinned:
                continue
            if d in out and dimension_type_name(out[d]) != dimension_type_name(t):
                raise ValueError(
                    f"input {param!r}: dimension {d!r} is {dimension_type_name(t)} on {v.handle.name} "
                    f"but {dimension_type_name(out[d])} on another input"
                )
            out.setdefault(d, t)
    return out


class Step(ABC):
    """What a step makes, waiting for ``.using(target, **inputs)`` to say how.

    Each kind defines its own public ``using``, with its own parameter name and return type, and
    calls ``_bind`` for what the kinds share.
    """

    #: ``build`` or ``serve``, for messages.
    verb: str = ""

    def __init__(self, names: Sequence[str]) -> None:
        self.names = tuple(names)

    def _bind(self, target: Any, args: Mapping[str, Any]) -> List[ArtifactHandle]:
        """Bind the target and its inputs. Nothing runs. Returns one handle per output, in order."""
        inputs: Dict[str, Any] = {k: Query(handle=v) if isinstance(v, ArtifactHandle) else v for k, v in args.items()}
        for k, v in inputs.items():
            if isinstance(v, Query) and v.handle.endpoint:
                raise TypeError(f"{self}: {k}={v.handle.name} is an endpoint made by factory.serve, not an artifact")
            self._check_input(k, v)
        dims = self._dimensions(inputs)
        # Some dimensions are pending the registry: a source declared without partitions=.
        unresolved = any(
            isinstance(v, Query) and v.handle.registry and not v.handle.partitions for v in inputs.values()
        )
        build = self._make(target, inputs, dims, unresolved)
        handles = [self._handle(n, dims, build, unresolved) for n in self._outputs()]
        build.handles.extend(handles)
        return handles

    def _dimensions(self, inputs: Mapping[str, Any]) -> Dict[str, DimensionType]:
        return infer_partitions(inputs)

    def _outputs(self) -> Sequence[str]:
        return self.names

    @abstractmethod
    def _check_input(self, param: str, value: Any) -> None:
        """Raise when this kind of step cannot take ``value`` for ``param``."""

    @abstractmethod
    def _make(
        self, target: Any, inputs: Dict[str, Any], dims: Mapping[str, DimensionType], unresolved: bool
    ) -> "Build":
        """Check the target against the inputs and make the graph's build for it."""

    @abstractmethod
    def _handle(self, name: str, dims: Mapping[str, DimensionType], build: "Build", unresolved: bool) -> ArtifactHandle:
        """The handle of one thing this step makes."""

    def __str__(self) -> str:
        return f"{self.verb}({', '.join(repr(n) for n in self.names)})"
