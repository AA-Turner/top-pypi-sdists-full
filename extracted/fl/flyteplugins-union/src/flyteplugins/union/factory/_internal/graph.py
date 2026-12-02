"""The factory graph: artifacts, and the builds that make them.

An artifact is a handle. A build is one task call that makes one or more artifacts from
other artifacts and constants. The graph is what a factory serializes into its task's
``custom`` metadata at deploy time and what the driver reconstructs at run time. It is
plain JSON so the console can render it and the resolver can carry it as a string.

The JSON keys are ``nodes`` (artifacts) and ``edges`` (builds).
"""

from __future__ import annotations

import base64
import gzip
import hashlib
import json
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Dict, List, Literal, Mapping, Optional, get_args

from flyteplugins.union.factory._build import SKIP
from flyteplugins.union.factory._granularity import TimeRange, _Granularity
from flyteplugins.union.factory._internal.handle import ArtifactHandle, Query
from flyteplugins.union.factory._partition import PartitionValue

if TYPE_CHECKING:
    from flyte import TaskTemplate
    from flyte.app import AppEnvironment

GRAPH_SCHEMA_VERSION = 2

#: Inputs the factory task gains when it has triggers: the trigger's name, a schedule's fire
#: time, and a source event's value of each dimension (``at_<dim>``).
TRIGGER_INPUT = "trigger"
TIME_INPUT = "at"


def partition_input(dim: str) -> str:
    return f"at_{dim}"


#: Trigger names are Kubernetes-style labels: at most this long.
MAX_TRIGGER_NAME = 63
TriggerKind = Literal["source", "cron", "fixed_rate"]
TRIGGER_KINDS = get_args(TriggerKind)
#: Prefix of a compressed graph in the resolver's arguments. Not in the base64 alphabet, so an
#: older, uncompressed graph is still read as before.
_GZIP_PREFIX = "gz:"


@dataclass(frozen=True)
class TaskRef:
    """A deployed task, by name and scope, pinned to a version at deploy time."""

    name: str
    project: Optional[str] = None
    domain: Optional[str] = None
    version: Optional[str] = None

    def remote(self, project: Optional[str], domain: Optional[str]) -> Any:
        """The deployed task: the pinned version when there is one, otherwise the latest."""
        from flyte.remote import Task

        if self.version:
            return Task.get(self.name, project=project, domain=domain, version=self.version)
        return Task.get(self.name, project=project, domain=domain, auto_version="latest")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "project": self.project or "",
            "domain": self.domain or "",
            "version": self.version or "",
        }

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "TaskRef":
        return cls(
            name=d["name"],
            project=d.get("project") or None,
            domain=d.get("domain") or None,
            version=d.get("version") or None,
        )


@dataclass(frozen=True)
class AppBinding:
    """The app a serve step deploys.

    At deploy the factory serializes the app once, with a placeholder where each bound parameter's
    value goes, and stores it here. A materialization swaps the placeholders for the artifact
    versions it resolved and creates or updates the app; nothing else about the app changes.
    """

    name: str
    project: Optional[str] = None
    domain: Optional[str] = None
    #: base64 of the serialized ``flyteidl2.app.App``, with placeholders. Set at deploy.
    spec: str = ""
    #: parameter -> placeholder value written into ``spec``
    placeholders: Mapping[str, str] = field(default_factory=dict)
    #: For the console: the app's type (``vLLM``, ``FastAPI``, ...), its accelerator, and replicas.
    engine: str = ""
    gpu: str = ""
    replicas: str = ""
    #: How many GPUs the app gets; a model sharded for another count cannot be served.
    gpus: int = 0
    #: The ``AppEnvironment``. Authoring-time only; never serialized.
    env: Optional["AppEnvironment"] = field(default=None, compare=False, repr=False)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "project": self.project or "",
            "domain": self.domain or "",
            "spec": self.spec,
            "placeholders": dict(self.placeholders),
            "engine": self.engine,
            "gpu": self.gpu,
            "replicas": self.replicas,
            "gpus": self.gpus,
        }

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "AppBinding":
        return cls(
            name=d["name"],
            project=d.get("project") or None,
            domain=d.get("domain") or None,
            spec=d.get("spec", ""),
            placeholders=dict(d.get("placeholders", {})),
            engine=d.get("engine", ""),
            gpu=d.get("gpu", ""),
            replicas=d.get("replicas", ""),
            gpus=int(d.get("gpus", 0) or 0),
        )


@dataclass(frozen=True)
class TriggerDef:
    """What ``factory.on`` compiled to: an event and the targets it materializes.

    ``kind`` is ``source`` (a new version of ``source``), ``cron`` or ``fixed_rate``. Deploy makes
    one ``flyte.Trigger`` per target on the factory task.
    """

    name: str
    kind: TriggerKind
    targets: List[str]
    source: str = ""
    cron: str = ""
    timezone: str = "UTC"
    interval_minutes: int = 0
    #: A source event fires only for versions whose string partitions carry these values.
    filter: Mapping[str, str] = field(default_factory=dict)
    #: A schedule materializes the fire time moved back by this much.
    lag: Optional[TimeRange] = None

    def compiled_name(self, target: str) -> str:
        """The name of the ``flyte.Trigger`` that materializes ``target``: the trigger's own name
        when it has one target, else ``<name>-<target>``. A name too long for a label is cut short
        and ends in a hash of the whole, so two long names that share a prefix stay apart."""
        name = self.name if len(self.targets) == 1 else f"{self.name}-{target}"
        if len(name) <= MAX_TRIGGER_NAME:
            return name
        digest = hashlib.sha256(name.encode()).hexdigest()[:8]
        return f"{name[: MAX_TRIGGER_NAME - 9].rstrip('-_')}-{digest}"

    @property
    def event_label(self) -> str:
        if self.kind == "source":
            return f"new version of {self.source}"
        if self.kind == "cron":
            return f"cron {self.cron} {self.timezone}"
        return f"every {self.interval_minutes} minutes"

    def to_dict(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {"name": self.name, "kind": self.kind, "targets": list(self.targets)}
        if self.kind == "source":
            out["source"] = self.source
            out["filter"] = dict(self.filter)
        elif self.kind == "cron":
            out["cron"] = self.cron
            out["timezone"] = self.timezone
        else:
            out["interval_minutes"] = self.interval_minutes
        if self.lag is not None:
            out["lag"] = self.lag.to_dict()
        return out

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "TriggerDef":
        kind = d["kind"]
        if kind not in TRIGGER_KINDS:
            raise ValueError(f"trigger {d['name']}: unknown kind {kind!r}; expected one of {list(TRIGGER_KINDS)}")
        return cls(
            name=d["name"],
            kind=kind,
            targets=list(d.get("targets", [])),
            source=d.get("source", ""),
            cron=d.get("cron", ""),
            timezone=d.get("timezone") or "UTC",
            interval_minutes=int(d.get("interval_minutes", 0) or 0),
            filter=dict(d.get("filter", {})),
            lag=TimeRange.from_dict(d["lag"]) if d.get("lag") else None,
        )


def task_ref(task: Any) -> TaskRef:
    """Accept ``Task.get(...)``, a fetched ``TaskDetails``, a local task object, or a task name.

    A fetched remote task carries its scope and version; anything else is a name, resolved in
    the factory's scope at deploy.
    """
    if isinstance(task, str):
        return TaskRef(name=task)
    name = getattr(task, "name", None)
    if not isinstance(name, str) or not name:
        raise TypeError(
            f"using() expects a flyte.remote.Task reference, a task object, or a task name; got {type(task)!r}"
        )
    details = getattr(task, "_task", None) if hasattr(task, "fetch") else task
    task_id = getattr(getattr(details, "pb2", None), "task_id", None)
    if task_id is None:
        return TaskRef(name=name)
    return TaskRef(
        name=name, project=task_id.project or None, domain=task_id.domain or None, version=task_id.version or None
    )


@dataclass(frozen=True)
class Build:
    """One task call: what it reads, which artifacts it makes, how it runs.

    A serve step is a ``Build`` too, so planning, validation and the console treat it like any
    other step. It has ``app`` set, makes one endpoint, and its ``task`` names the app rather than
    a deployed task; its version is a hash of the serialized app.
    """

    task: TaskRef
    inputs: Mapping[str, Any]  # param -> Query | PartitionValue | constant
    #: One entry per task output, left to right. ``"_"`` marks an output that is not an artifact.
    outputs: List[str]
    runcontext: Mapping[str, Any] = field(default_factory=dict)
    backfill: str = "partition"  # or "range"
    #: The handles ``using()`` returned, one per named output. Authoring-time only; never serialized.
    handles: List[ArtifactHandle] = field(default_factory=list, compare=False, repr=False)
    #: The ``partitions=`` the build was declared with, or None when its dimensions follow from
    #: its inputs. Authoring-time only, so deploy can re-check it once registry sources resolve.
    declared_partitions: Optional[Mapping[str, Any]] = field(default=None, compare=False, repr=False)
    #: Set on a serve step: the app it deploys. ``task`` then names the app, not a deployed task.
    app: Optional[AppBinding] = None
    #: A task object passed to ``using()``, rather than a reference to a deployed task. Deploy
    #: deploys its environment first and pins the version it got. Authoring-time only; never serialized.
    local: Optional["TaskTemplate"] = field(default=None, compare=False, repr=False)

    @property
    def serve(self) -> bool:
        return self.app is not None

    @property
    def artifacts(self) -> List[str]:
        """The named outputs, in order."""
        return [o for o in self.outputs if o != SKIP]

    @property
    def id(self) -> str:
        """The first named output. Artifact names are unique in a graph; task names need not be."""
        return self.artifacts[0]

    def slot_of(self, artifact: str) -> int:
        return self.outputs.index(artifact)

    def answers_to(self, names: Any) -> bool:
        """True when ``names`` mentions this build by id, by any of its artifacts, or by task name."""
        return self.task.name in names or any(a in names for a in self.artifacts)

    @property
    def artifact_inputs(self) -> Dict[str, Query]:
        return {k: v for k, v in self.inputs.items() if isinstance(v, Query)}

    @property
    def partition_inputs(self) -> Dict[str, str]:
        """param -> dimension, for arguments that receive the instance's partition value."""
        return {k: v.dim for k, v in self.inputs.items() if isinstance(v, PartitionValue)}

    @property
    def constants(self) -> Dict[str, Any]:
        return {k: v for k, v in self.inputs.items() if not isinstance(v, (Query, PartitionValue))}

    def to_dict(self) -> Dict[str, Any]:
        inputs: Dict[str, Any] = {}
        for k, v in self.inputs.items():
            if isinstance(v, Query):
                inputs[k] = {"query": v.to_dict()}
            elif isinstance(v, PartitionValue):
                inputs[k] = v.to_dict()
            else:
                inputs[k] = {"constant": v}
        out = {
            "id": self.id,
            "task": self.task.to_dict(),
            "inputs": inputs,
            "outputs": list(self.outputs),
            "runcontext": dict(self.runcontext),
            "backfill": self.backfill,
        }
        if self.app is not None:
            out["app"] = self.app.to_dict()
        return out

    @classmethod
    def from_dict(cls, d: Mapping[str, Any], handles: Mapping[str, ArtifactHandle]) -> "Build":
        inputs: Dict[str, Any] = {}
        for k, v in dict(d.get("inputs", {})).items():
            if "query" in v:
                inputs[k] = Query.from_dict(v["query"], handles)
            elif "partition" in v:
                inputs[k] = PartitionValue(dim=v["partition"])
            else:
                inputs[k] = v.get("constant")
        return cls(
            task=TaskRef.from_dict(d["task"]),
            inputs=inputs,
            outputs=list(d.get("outputs", [])),
            runcontext=dict(d.get("runcontext", {})),
            backfill=d.get("backfill", "partition"),
            app=AppBinding.from_dict(d["app"]) if d.get("app") else None,
        )


@dataclass
class Graph:
    name: str
    nodes: Dict[str, ArtifactHandle]
    edges: List[Build]  # the builds; the JSON key stays "edges"
    produces: List[str]
    description: str = ""
    project: Optional[str] = None
    domain: Optional[str] = None
    triggers: List[TriggerDef] = field(default_factory=list)

    # -- lookups ---------------------------------------------------------------------

    def producer_of(self, artifact: str) -> Optional[Build]:
        for e in self.edges:
            if artifact in e.artifacts:
                return e
        return None

    def consumers_of(self, artifact: str) -> List[Build]:
        return [e for e in self.edges if any(q.handle.name == artifact for q in e.artifact_inputs.values())]

    def upstream_of(self, artifact: str) -> List[str]:
        e = self.producer_of(artifact)
        return [] if e is None else [q.handle.name for q in e.artifact_inputs.values()]

    def topological_nodes(self) -> List[str]:
        """Artifacts ordered so that every producer's inputs come first. Sources first."""
        seen: Dict[str, bool] = {}
        order: List[str] = []

        def visit(n: str, stack: tuple) -> None:
            if n in seen:
                if not seen[n]:
                    raise ValueError(f"Cycle in factory graph through {' -> '.join((*stack, n))}")
                return
            seen[n] = False
            for up in self.upstream_of(n):
                visit(up, (*stack, n))
            seen[n] = True
            order.append(n)

        for n in self.nodes:
            visit(n, ())
        return order

    def validate_structure(self) -> List[str]:
        """Static checks that need no remote calls. Returns a list of problems (empty is good)."""
        problems: List[str] = []
        produced: Dict[str, str] = {}
        # Sources declared without partitions= get their dimensions from the registry at deploy;
        # until then, checks that depend on dimensions are deferred.
        unresolved = any(h.registry and not h.partitions for h in self.nodes.values())
        for e in self.edges:
            if not e.artifacts:
                problems.append(f"build using {e.task.name} names no artifact")
                continue
            for a in e.artifacts:
                if a not in self.nodes:
                    problems.append(f"build {e.id} makes {a}, which is not an artifact of this factory")
                if a in produced:
                    problems.append(f"{a} is made by both build {produced[a]} and build {e.id}")
                produced[a] = e.id
                if self.nodes.get(a) is not None and self.nodes[a].source:
                    problems.append(f"{a} is a source but build {e.id} makes it")
            dims = list(self.nodes[e.id].partitions) if e.id in self.nodes else []
            for a in e.artifacts[1:]:
                if a in self.nodes and list(self.nodes[a].partitions) != dims:
                    problems.append(f"build {e.id}: {a} and {e.id} come from one task call and must share partitions")
            for k, q in e.artifact_inputs.items():
                if q.handle.name not in self.nodes:
                    problems.append(f"build {e.id} input {k} reads unknown artifact {q.handle.name}")
                elif self.nodes[q.handle.name].endpoint:
                    problems.append(
                        f"build {e.id} input {k} reads {q.handle.name}, which is an endpoint, not an artifact"
                    )
                if unresolved:
                    continue
                if q.kind in ("all", "window") and q.dim not in q.handle.partitions:
                    problems.append(f"build {e.id} input {k}: {q.handle.name} has no dimension {q.dim}")
            for param, dim in e.partition_inputs.items():
                if dim not in dims and not unresolved:
                    problems.append(f"build {e.id}: {param}=partition({dim!r}) but its outputs have dimensions {dims}")
        for n, h in self.nodes.items():
            if not h.source and n not in produced:
                problems.append(f"{n} has no build and is not a source")
        for o in self.produces:
            if o not in self.nodes:
                problems.append(f"produces {o}, which is not an artifact of this factory")
        problems += self._check_endpoints(unresolved)
        names = [t.name for t in self.triggers]
        same = {n for n in names if names.count(n) > 1}
        for n in sorted(same):
            problems.append(f"two triggers are named {n}; pass name= to factory.on")
        compiled = [t.compiled_name(target) for t in self.triggers if t.name not in same for target in t.targets]
        for n in sorted({n for n in compiled if compiled.count(n) > 1}):
            problems.append(f"two triggers compile to the name {n}; pass name= to factory.on to tell them apart")
        for t in self.triggers:
            if not t.targets:
                problems.append(f"trigger {t.name}: nothing the factory produces depends on its event")
            for target in t.targets:
                if target not in self.nodes:
                    problems.append(f"trigger {t.name}: {target} is not in this factory")
                elif self.nodes[target].source:
                    problems.append(f"trigger {t.name}: {target} is a source; a trigger materializes what is built")
            if t.kind == "source":
                src = self.nodes.get(t.source)
                if src is None or not src.source:
                    problems.append(f"trigger {t.name}: {t.source} is not a source of this factory")
                    continue
                if (src.project and src.project != self.project) or (src.domain and src.domain != self.domain):
                    # OnArtifact watches the factory task's own project and domain.
                    problems.append(
                        f"trigger {t.name}: {t.source} lives in {src.project or self.project}/"
                        f"{src.domain or self.domain}; a trigger can only watch sources in the factory's own "
                        f"project and domain"
                    )
                if not unresolved:
                    for d in t.filter:
                        if d not in src.partitions:
                            problems.append(f"trigger {t.name}: {t.source} has no partition dimension {d!r}")
                        elif isinstance(src.partitions[d], _Granularity):
                            problems.append(f"trigger {t.name}: {d} is a time dimension; filters match strings")
        # Each dimension a source event binds is one task input, so it needs one type across sources.
        bound: Dict[str, Any] = {}
        for t in self.triggers:
            src = self.nodes.get(t.source) if t.kind == "source" else None
            for d, dt in (src.partitions if src is not None and not unresolved else {}).items():
                other = bound.setdefault(d, dt)
                if type(other) is not type(dt) or other != dt:
                    problems.append(
                        f"trigger {t.name}: dimension {d!r} has a different type on {t.source} than on "
                        f"another triggering source; rename one of them"
                    )
        try:
            self.topological_nodes()
        except ValueError as e:
            problems.append(str(e))
        return problems

    def _check_endpoints(self, unresolved: bool) -> List[str]:
        """An endpoint is one app, so it serves one partition at a time: the newest. That needs its
        partitions to have an order, so an endpoint has at most one dimension, and it is a time."""
        if unresolved:
            return []
        problems = []
        for n, h in self.nodes.items():
            if not h.endpoint or not h.partitions:
                continue
            if len(h.partitions) > 1 or not isinstance(next(iter(h.partitions.values())), _Granularity):
                problems.append(
                    f"endpoint {n} would be partitioned by {list(h.partitions)}; an endpoint serves one partition, "
                    f"so it takes at most one time dimension. Pin the others with .select(...) or collapse "
                    f"them with .all(...)"
                )
        return problems

    # -- serialization ---------------------------------------------------------------

    def to_dict(self) -> Dict[str, Any]:
        out = {
            "schema": GRAPH_SCHEMA_VERSION,
            "name": self.name,
            "description": self.description,
            "project": self.project or "",
            "domain": self.domain or "",
            "produces": list(self.produces),
            "nodes": [h.to_dict() for h in self.nodes.values()],
            "edges": [e.to_dict() for e in self.edges],
        }
        if self.triggers:
            out["triggers"] = [t.to_dict() for t in self.triggers]
        return out

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> "Graph":
        handles = {h["name"]: ArtifactHandle.from_dict(h) for h in d.get("nodes", [])}
        return cls(
            name=d["name"],
            nodes=handles,
            edges=[Build.from_dict(raw, handles) for raw in d.get("edges", [])],
            produces=list(d.get("produces", [])),
            description=d.get("description", ""),
            project=d.get("project") or None,
            domain=d.get("domain") or None,
            triggers=[TriggerDef.from_dict(t) for t in d.get("triggers", [])],
        )

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))

    @classmethod
    def from_json(cls, s: str) -> "Graph":
        return cls.from_dict(json.loads(s))

    def to_b64(self) -> str:
        """The graph as one compact string for the factory task's arguments, which have a size limit."""
        packed = gzip.compress(self.to_json().encode(), mtime=0)
        return _GZIP_PREFIX + base64.urlsafe_b64encode(packed).decode()

    @classmethod
    def from_b64(cls, s: str) -> "Graph":
        if s.startswith(_GZIP_PREFIX):
            raw = gzip.decompress(base64.urlsafe_b64decode(s[len(_GZIP_PREFIX) :].encode()))
        else:
            raw = base64.urlsafe_b64decode(s.encode())  # a factory deployed before compression
        return cls.from_json(raw.decode())

    # -- rendering -------------------------------------------------------------------

    def to_mermaid(self) -> str:
        lines = ["flowchart LR"]
        lanes: Dict[str, List[str]] = {}
        for n, h in self.nodes.items():
            scope = "/".join(p for p in (h.project or self.project, h.domain or self.domain) if p) or "local"
            lanes.setdefault(scope, []).append(n)
        for scope, names in lanes.items():
            lines.append(f'  subgraph "{scope}"')
            for n in names:
                h = self.nodes[n]
                dims = ", ".join(
                    f"{d}: {t if isinstance(t, str) else getattr(t, 'name', getattr(t, '__name__', t))}"
                    for d, t in h.partitions.items()
                )
                tag = " (source)" if h.source else (" (produces)" if n in self.produces else "")
                if h.endpoint:
                    lines.append(f'    {n}(["{n} (endpoint)"])')
                    continue
                lines.append(f'    {n}["{n}{tag}<br/>[{dims}]"]')
            lines.append("  end")
        for e in self.edges:
            for k, q in e.artifact_inputs.items():
                label = "serve" if e.serve else e.task.name
                for out in e.artifacts:
                    lines.append(f'  {q.handle.name} -- "{label} · {q.describe()}" --> {out}')
        return "\n".join(lines)
