"""``factory.build(*names).using(task, **args)``: one task call and the artifacts it makes."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Dict, List, Mapping, Optional, Sequence, Tuple, Union

from flyteplugins.union.factory._granularity import DimensionType
from flyteplugins.union.factory._internal.handle import ARTIFACT_KINDS, ArtifactHandle, ArtifactKind, Query, _check_dims
from flyteplugins.union.factory._internal.partitions import dimension_type_name
from flyteplugins.union.factory._internal.step import Step
from flyteplugins.union.factory._partition import PartitionValue

if TYPE_CHECKING:
    from flyteplugins.union.factory._internal.graph import Build

#: In a build's output list, this name marks a task output that is not an artifact.
SKIP = "_"


#: `runcontext=` keys a build can set. A materialization is one run and every build is a child
#: action in it, so only settings that apply per action are honored. Another project or domain,
#: labels, notifications and other run-level settings need a run of the build's own, which is not
#: supported yet (see the TODO in `_internal.driver._Driver._call_edge`).
PER_ACTION_RUNCONTEXT = ("queue", "env_vars", "service_account")


def check_declared_partitions(
    declared: Mapping[str, DimensionType], inferred: Mapping[str, DimensionType]
) -> List[str]:
    """Why a build's ``partitions=`` does not cover what its inputs carry; empty when it does.

    An explicit ``partitions=`` must name every inferred dimension with the same type; it may
    add dimensions no input has.
    """
    problems: List[str] = []
    for d, t in inferred.items():
        if d not in declared:
            problems.append(
                f"inputs carry dimension {d!r} but partitions= leaves it out; "
                f"collapse it with .all({d!r}) or pin it with .select({d}=...)"
            )
        elif dimension_type_name(declared[d]) != dimension_type_name(t):
            problems.append(
                f"dimension {d!r} is {dimension_type_name(declared[d])} in partitions= "
                f"but {dimension_type_name(t)} on its inputs"
            )
    return problems


class BuildSpec(Step):
    """What is being made and how it should run. Call ``.using(task, **args)`` to say how to make it."""

    verb = "build"

    def __init__(
        self,
        outputs: Tuple[str, ...],
        *,
        partitions: Optional[Mapping[str, DimensionType]],
        runcontext: Optional[Mapping[str, Any]],
        backfill: str,
        project: Optional[str],
        domain: Optional[str],
        kind: Union[None, ArtifactKind, Mapping[str, ArtifactKind]],
        description: str,
    ) -> None:
        if not outputs:
            raise ValueError("build() needs at least one artifact name")
        named = [o for o in outputs if o != SKIP]
        if not named:
            raise ValueError(f'build() names no artifact; every output is "{SKIP}"')
        for o in named:
            if not isinstance(o, str) or not o:
                raise TypeError(f'build() takes artifact names, or "{SKIP}" to skip a task output; got {o!r}')
        dupes = sorted({o for o in named if named.count(o) > 1})
        if dupes:
            raise ValueError(f"build() names {dupes} more than once")
        for k in kind.values() if isinstance(kind, Mapping) else [kind]:
            if k is not None and k not in ARTIFACT_KINDS:
                raise ValueError(f"build(kind={k!r}): an artifact kind is one of {list(ARTIFACT_KINDS)}")
        if isinstance(kind, Mapping) and set(kind) - set(named):
            raise ValueError(f"build(kind=...) names {sorted(set(kind) - set(named))}, which this build does not make")
        if backfill not in ("partition", "range"):
            raise ValueError("backfill must be 'partition' or 'range'")
        super().__init__(outputs)
        self.partitions = _check_dims(partitions) if partitions is not None else None
        self.runcontext = dict(runcontext or {})
        self.backfill = backfill
        self.project = project
        self.domain = domain
        self.kind = kind
        self.description = description

    def using(self, task: Any, **args: Any) -> Union[ArtifactHandle, Tuple[ArtifactHandle, ...]]:
        """Bind the task and its arguments, like ``functools.partial(task, **args)``. Nothing runs.

        Each argument is an artifact handle (same partition), a mapping on a handle
        (``.all``, ``.window``, ``.select``), ``factory.partition(dim)``, or a constant.
        Returns one handle per named output, in order; a single handle when there is one.
        """
        handles = self._bind(task, args)
        return handles[0] if len(handles) == 1 else tuple(handles)

    def _check_input(self, param: str, value: Any) -> None:
        if isinstance(value, (Query, PartitionValue)):
            return
        try:
            json.dumps(value)
        except TypeError:
            raise TypeError(
                f"{self}: {param}={value!r} is not JSON; constants must be JSON values "
                f"(str, int, float, bool, list, dict) because the graph is stored as JSON"
            ) from None

    def _dimensions(self, inputs: Mapping[str, Any]) -> Dict[str, DimensionType]:
        inferred = super()._dimensions(inputs)
        if self.partitions is None:
            return inferred
        for why in check_declared_partitions(self.partitions, inferred):
            raise ValueError(f"{self}: {why}")
        return dict(self.partitions)

    def _outputs(self) -> Sequence[str]:
        return [o for o in self.names if o != SKIP]

    def _make(
        self, target: Any, inputs: Dict[str, Any], dims: Mapping[str, DimensionType], unresolved: bool
    ) -> "Build":
        from flyteplugins.union.factory._internal.graph import Build, task_ref

        for k, v in inputs.items():
            if isinstance(v, PartitionValue) and v.dim not in dims and not unresolved:
                raise ValueError(f"{self}: {k}=partition({v.dim!r}) but the outputs have dimensions {list(dims)}")
        return Build(
            task=task_ref(target),
            inputs=inputs,
            outputs=list(self.names),
            runcontext=dict(self.runcontext),
            backfill=self.backfill,
            declared_partitions=dict(self.partitions) if self.partitions is not None else None,
            local=target if _is_local_task(target) else None,
        )

    def _handle(self, name: str, dims: Mapping[str, DimensionType], build: "Build", unresolved: bool) -> ArtifactHandle:
        return ArtifactHandle(
            name=name,
            project=self.project,
            domain=self.domain,
            type=None,  # read from the task's interface at deploy
            partitions=dict(dims),
            kind=self.kind.get(name) if isinstance(self.kind, Mapping) else self.kind,
            description=self.description,
            producer=build,
            registry=unresolved,
        )


def _is_local_task(task: Any) -> bool:
    """A task object defined in code, as opposed to a reference to a deployed task."""
    from flyte import TaskTemplate

    return isinstance(task, TaskTemplate)


def build(
    *outputs: str,
    partitions: Optional[Mapping[str, DimensionType]] = None,
    runcontext: Optional[Mapping[str, Any]] = None,
    backfill: str = "partition",
    project: Optional[str] = None,
    domain: Optional[str] = None,
    kind: Union[None, ArtifactKind, Mapping[str, ArtifactKind]] = None,
    description: str = "",
) -> BuildSpec:
    """Name the artifact (or artifacts) one task call makes. Follow with ``.using(task, **args)``.

    ``outputs`` lines up with the task's return tuple, left to right. Use ``"_"`` for an
    output that is not an artifact::

        events = factory.build("events").using(clean, raw=raw_events)
        model, metrics = factory.build("_", "model", "metrics", "_").using(train, data=features)

    Args:
        partitions: Only needed when the outputs have a dimension none of the inputs carry.
            Otherwise the dimensions follow from the inputs.
        runcontext: Settings for this build's task call: ``queue``, ``env_vars``,
            ``service_account``. Anything that needs a run of its own is rejected at deploy.
        backfill: ``"partition"`` (one action per partition) or ``"range"``.
        project, domain: Where the artifacts are published. Built artifacts are published in the
            materialization's run, so these must match the factory's scope.
        kind: Artifact kind (``"model"``, ``"data"`` or ``"generic"``), or a mapping of artifact
            name to kind.
    """
    return BuildSpec(
        tuple(outputs),
        partitions=partitions,
        runcontext=runcontext,
        backfill=backfill,
        project=project,
        domain=domain,
        kind=kind,
        description=description,
    )
