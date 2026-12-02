"""Deploying a factory: resolve sources against the registry, validate against deployed tasks, compile, register.

Registry access goes through ``registry_schema``, ``registry_type`` and ``registry_declare`` so
the resolution logic is testable with fakes.
"""

from __future__ import annotations

import dataclasses
import inspect
import typing
from typing import TYPE_CHECKING, Any, Dict, List, Mapping, Optional, Tuple, TypedDict

from flyteplugins.union.factory._build import PER_ACTION_RUNCONTEXT, SKIP, check_declared_partitions
from flyteplugins.union.factory._granularity import DimensionType, _Granularity
from flyteplugins.union.factory._internal.graph import Build, Graph, TaskRef
from flyteplugins.union.factory._internal.handle import Query
from flyteplugins.union.factory._internal.partitions import (
    dimension_type_name,
    dimensions_from_schema,
    schema_difference,
)
from flyteplugins.union.factory._internal.step import infer_partitions
from flyteplugins.union.factory._partition import PartitionValue

if TYPE_CHECKING:
    from flyteplugins.union.factory._factory import Factory


class FactoryValidationError(ValueError):
    def __init__(self, problems: List[str]):
        super().__init__("Factory validation failed:\n  - " + "\n  - ".join(problems))
        self.problems = problems


def _type_label(t: Any) -> str:
    return getattr(t, "__name__", None) or str(t)


def _is_list_type(t: Any) -> bool:
    return t is list or typing.get_origin(t) in (list, List)


def check_build(
    build: Build,
    graph: Graph,
    params: List[str],
    required: List[str],
    defaults: List[str],
    outputs: List[Any],
    input_types: Optional[Mapping[str, Any]] = None,
):
    """Check one build against its task's interface.

    Returns ``(problems, inputs, types)``: the inputs with same-named partition parameters filled
    in, and the value type of each named output. Pure, so it is testable without a deployed task.
    ``input_types`` (parameter -> Python type), when given, lets list-valued mappings (``all``,
    ``window``) be checked against list parameters and single artifacts against non-list ones.
    """
    problems: List[str] = []
    who = f"build {build.id} ({build.task.name})"
    inputs: Dict[str, Any] = dict(build.inputs)
    for k in inputs:
        if k not in params:
            problems.append(f"{who}: {k!r} is not a parameter of the task; parameters are {sorted(params)}")
    for k, q in build.artifact_inputs.items():
        t = (input_types or {}).get(k)
        if t is None:
            continue
        if q.is_list and not _is_list_type(t):
            problems.append(
                f"{who}: {k}={q.handle.name}.{q.describe()} passes a list, but the parameter is {_type_label(t)}"
            )
        elif not q.is_list and _is_list_type(t):
            problems.append(f"{who}: {k}={q.handle.name} passes one artifact, but the parameter is a list")
    # A parameter left unset that is named like a partition dimension receives that partition's value.
    dims = list(graph.nodes[build.id].partitions) if build.id in graph.nodes else []
    for k in params:
        if k not in inputs and k in dims:
            inputs[k] = PartitionValue(dim=k)
    for k in required:
        if k not in inputs and k not in defaults:
            problems.append(f"{who}: required parameter {k!r} is not given and is not a partition dimension")

    slots = list(build.outputs)
    if len(slots) != len(outputs):
        signature = ", ".join(_type_label(t) for t in outputs) or "nothing"
        if len(slots) == 1:
            example = ", ".join([f'"{slots[0]}"'] + [f'"{SKIP}"'] * (len(outputs) - 1))
            problems.append(
                f"{who}: the task returns {len(outputs)} outputs ({signature}); say which one is "
                f'{slots[0]}, using "{SKIP}" for the rest, e.g. build({example})'
            )
        else:
            problems.append(
                f"{who}: build names {len(slots)} outputs ({', '.join(slots)}) "
                f"but the task returns {len(outputs)} ({signature})"
            )
        return problems, inputs, {}
    types = {name: outputs[i] for i, name in enumerate(slots) if name != SKIP}
    for name, t in types.items():
        if not _is_artifactable(t):
            problems.append(
                f"{who}: output {name} is {_type_label(t)}; an artifact must be a flyte.io.File, Dir or DataFrame"
            )
    return problems, inputs, types


def _is_artifactable(t: Any) -> bool:
    from flyte.io import DataFrame, Dir, File

    return isinstance(t, type) and issubclass(t, (File, Dir, DataFrame))


# -- registry access (monkeypatched in tests) --------------------------------------------------


def registry_schema(name: str, project: Optional[str], domain: Optional[str]) -> Any:
    """The registry's ``PartitionSchema`` for an artifact name, or None when it has none."""
    from flyte.remote import Artifact

    from flyteplugins.union.factory._internal.registry import _is_not_found

    try:
        return Artifact.get_schema(name, project=project, domain=domain)
    except Exception as e:
        if _is_not_found(e):
            return None
        raise


def registry_type(name: str, project: Optional[str], domain: Optional[str]) -> Any:
    """The Python type of the artifact's latest version, or None when it has no version yet."""
    from flyte.remote import Artifact
    from flyte.types import TypeEngine

    from flyteplugins.union.factory._internal.registry import _is_not_found

    try:
        a = Artifact.get(name, project=project, domain=domain)
    except Exception as e:
        if _is_not_found(e):
            return None
        raise
    return TypeEngine.guess_python_type(a.pb2.spec.type)


def registry_declare(name: str, dims: Mapping[str, DimensionType], project: Optional[str], domain: Optional[str]):
    """Fix the partition keys of an artifact name in the registry."""
    from flyte.remote import Artifact

    spec: Dict[str, Any] = {d: (t.registry if isinstance(t, _Granularity) else str) for d, t in dims.items()}
    return Artifact.declare(name, partitions=spec, project=project, domain=domain)


# -- source resolution ------------------------------------------------------------------------


def resolve_sources(graph: Graph, *, declare_sources: bool = True) -> List[str]:
    """Fill each source's dimensions and type from the registry, or check them against it.

    A source declared without ``partitions=`` takes the registry's schema and must have one. A
    source with declared partitions must agree with the registry when it has a schema.

    With ``declare_sources``, every source's schema is then locked with ``Artifact.declare``
    unless it already is, including an empty one. A name whose versions are all unpartitioned has
    no schema of its own, and the first version published with keys would otherwise become its
    schema, silently changing what this factory reads. Once declared, such a version is stored as
    a mismatch instead. Returns problems; mutates ``graph.nodes``.
    """
    problems: List[str] = []
    for name, node in list(graph.nodes.items()):
        if not node.source:
            continue
        project = node.project or graph.project
        domain = node.domain or graph.domain
        schema = registry_schema(name, project, domain)
        dims: Mapping[str, DimensionType] = node.partitions
        if node.registry:
            if schema is None:
                problems.append(
                    f"source {name}: the registry has no partition schema for it; pass partitions= to "
                    f"factory.source or publish a first version"
                )
                continue
            dims = dimensions_from_schema(schema)
        elif schema is not None:
            why = schema_difference(node.partitions, schema)
            if why:
                problems.append(f"source {name}: partitions do not match the registry: {why}")
                continue
        if declare_sources and (schema is None or not getattr(schema, "declared", False)):
            registry_declare(name, dims, project, domain)
        node_type = node.type
        if node_type is None:
            node_type = registry_type(name, project, domain)
        graph.nodes[name] = dataclasses.replace(node, partitions=dict(dims), type=node_type, registry=False)
    return problems


def refresh_partitions(graph: Graph) -> List[str]:
    """Re-derive every built artifact's dimensions after sources were resolved.

    Builds infer their outputs' dimensions from their inputs at authoring time; a registry-resolved
    source had none then. Walks builds in dependency order, points each input at the current
    handle, and applies the same rule as ``build(...).using``: an explicit ``partitions=`` must
    cover every inferred dimension and is kept as declared; otherwise the inferred dimensions are
    the outputs' dimensions. Returns problems.
    """
    problems: List[str] = []
    rank = {n: i for i, n in enumerate(graph.topological_nodes())}
    for build in sorted(graph.edges, key=lambda b: rank.get(b.id, 0)):
        inputs = {
            k: dataclasses.replace(v, handle=graph.nodes[v.handle.name]) if isinstance(v, Query) else v
            for k, v in build.inputs.items()
        }
        try:
            dims = infer_partitions(inputs)
        except ValueError as e:
            problems.append(f"build {build.id}: {e}")
            continue
        if build.declared_partitions is not None:
            found = check_declared_partitions(build.declared_partitions, dims)
            problems.extend(f"build {build.id}: {why}" for why in found)
            if found:
                continue
            dims = dict(build.declared_partitions)
        for name in build.artifacts:
            if name in graph.nodes:
                graph.nodes[name] = dataclasses.replace(graph.nodes[name], partitions=dict(dims), registry=False)
        object.__setattr__(build, "inputs", inputs)
    return problems


def check_shared_dimensions(graph: Graph) -> List[str]:
    """Dimensions that share a name across artifacts must agree in type and granularity."""
    problems: List[str] = []
    seen: Dict[str, tuple[str, DimensionType]] = {}
    for name, node in graph.nodes.items():
        for d, t in node.partitions.items():
            if d not in seen:
                seen[d] = (name, t)
                continue
            other, ot = seen[d]
            if dimension_type_name(ot) != dimension_type_name(t):
                problems.append(
                    f"dimension {d!r} is {dimension_type_name(ot)} on {other} but {dimension_type_name(t)} on {name}; "
                    f"a dimension shared by name must have one type"
                )
    return problems


def declare_built(graph: Graph) -> None:
    """Lock the schema of every built artifact the registry has not declared, including an empty one.

    For the same reason as sources: an unpartitioned name has no schema until a version with keys
    fixes one, and that version would not have to come from this factory.
    """
    for name, node in graph.nodes.items():
        if node.source or node.endpoint:
            continue
        project, domain = node.project or graph.project, node.domain or graph.domain
        schema = registry_schema(name, project, domain)
        if schema is None or not getattr(schema, "declared", False):
            registry_declare(name, node.partitions, project, domain)


def check_built_against_registry(graph: Graph) -> List[str]:
    """A built artifact's dimensions must agree with the schema the registry already holds for
    its name. The registry fixes the keys with the first version; a factory publishing other keys
    would make versions that disagree with every other version of the name. Catching it at deploy
    points at the fix: agree with the schema, or make a new artifact name."""
    problems: List[str] = []
    for name, node in graph.nodes.items():
        if node.source or node.endpoint:
            continue
        schema = registry_schema(name, node.project or graph.project, node.domain or graph.domain)
        if schema is None:
            continue
        why = schema_difference(node.partitions, schema)
        if why:
            problems.append(
                f"{name}: the registry already fixes this artifact's partitions and this build disagrees: {why}. "
                f"Match the registry or publish under a new artifact name"
            )
    return problems


def check_one_run(graph: Graph) -> List[str]:
    """What a materialization, one run with every build as a child action, can honor.

    A build's runcontext may only carry per-action settings, and a built artifact is published in
    the materialization's own project and domain. Anything else needs a run of the build's own.
    """
    problems: List[str] = []
    for e in graph.edges:
        extra = sorted(set(e.runcontext) - set(PER_ACTION_RUNCONTEXT))
        if extra:
            problems.append(
                f"build {e.id}: runcontext {extra} needs a run of the build's own, which factories do not "
                f"support yet; allowed keys are {list(PER_ACTION_RUNCONTEXT)}"
            )
    for name, node in graph.nodes.items():
        if node.source:
            continue
        project, domain = node.project or graph.project, node.domain or graph.domain
        if (project, domain) != (graph.project, graph.domain):
            problems.append(
                f"{name}: built artifacts are published in the factory's scope ({graph.project}/{graph.domain}), "
                f"not {project}/{domain}"
            )
    return problems


def resolve_and_validate(graph: Graph, *, declare_sources: bool = True) -> Graph:
    """Resolve sources against the registry and every build's task, pin task versions, and check each build."""
    from flyte._initialize import get_init_config

    cfg = get_init_config()
    graph.project = graph.project or cfg.project
    graph.domain = graph.domain or cfg.domain

    problems = resolve_sources(graph, declare_sources=declare_sources)
    if problems:
        raise FactoryValidationError(problems)
    problems = refresh_partitions(graph)
    if problems:
        raise FactoryValidationError(problems)
    problems = (
        graph.validate_structure()
        + check_shared_dimensions(graph)
        + check_one_run(graph)
        + check_built_against_registry(graph)
    )
    pinned: List[Build] = []
    for e in graph.edges:
        project = e.task.project or graph.project
        domain = e.task.domain or graph.domain
        if e.serve:
            pinned.append(e)  # an app, not a task: prepare_serve checks and records it
            continue
        try:
            version, iface = _task_interface(e, project, domain)
        except Exception as ex:
            problems.append(f"build {e.id}: cannot resolve deployed task {e.task.name} in {project}/{domain}: {ex}")
            continue
        found, inputs, types = check_build(e, graph, **iface)
        problems.extend(found)
        for name, t in types.items():
            node = graph.nodes.get(name)
            if node is not None and node.type is None:
                graph.nodes[name] = dataclasses.replace(node, type=t)
        pinned.append(
            Build(
                task=TaskRef(name=e.task.name, project=project, domain=domain, version=version),
                inputs=inputs,
                outputs=list(e.outputs),
                runcontext=e.runcontext,
                backfill=e.backfill,
            )
        )
    if problems:
        raise FactoryValidationError(problems)
    graph.edges = pinned
    if declare_sources:
        declare_built(graph)
    return graph


class _Interface(TypedDict):
    """A task's interface, as ``check_build`` takes it."""

    params: List[str]
    required: List[str]
    defaults: List[str]
    outputs: List[Any]
    input_types: Dict[str, Any]


def _native_interface(task: Any) -> _Interface:
    native = task.native_interface
    return {
        "params": list(native.inputs),
        "required": [k for k, (_, d) in native.inputs.items() if d is inspect.Parameter.empty],
        "defaults": [k for k, (_, d) in native.inputs.items() if d is not inspect.Parameter.empty],
        "outputs": list(native.outputs.values()),
        "input_types": {k: t for k, (t, _) in native.inputs.items()},
    }


def check_local_tasks(graph: Graph) -> List[str]:
    """Arguments a task object given to ``using()`` does not take. Checked before its environment
    is deployed, so a typo costs nothing; the full check runs after deploy, against what shipped."""
    problems: List[str] = []
    for e in graph.edges:
        if e.local is None:
            continue
        params = _native_interface(e.local)["params"]
        for k in sorted(set(e.inputs) - set(params)):
            problems.append(
                f"build {e.id} ({e.task.name}): {k!r} is not a parameter of the task; parameters are {params}"
            )
    return problems


def _task_interface(e: Build, project: Optional[str], domain: Optional[str]) -> Tuple[Optional[str], _Interface]:
    """A build's task version and interface, as ``check_build`` takes it.

    A task object that was not deployed (a dry run) is checked against its own signature; anything
    else is fetched, at the version deploy pinned when it deployed the task itself.
    """
    if e.local is not None and not e.task.version:
        return None, _native_interface(e.local)
    details = e.task.remote(project, domain).fetch()
    iface = details.interface
    return details.version, {
        "params": list(iface.inputs),
        "required": list(details.required_args),
        "defaults": list(details.default_input_args),
        "outputs": list(iface.outputs.values()) if iface.outputs else [],
        "input_types": {k: v[0] for k, v in iface.inputs.items()},
    }


def deploy_local_tasks(graph: Graph, *, dryrun: bool) -> None:
    """Deploy the environments of task objects given to ``using()``, and pin each build to the
    version deployed, so the factory calls exactly the code that shipped with it. Mutates ``graph``."""
    import flyte

    envs: List[Any] = []
    for e in graph.edges:
        env = e.local.parent_env() if e.local is not None and e.local.parent_env is not None else None
        if env is not None and not any(env is x for x in envs):
            envs.append(env)
    if not envs or dryrun:
        return
    # Where each task went: flyte.deploy uses the configured project and domain, whatever the
    # factory's own scope, so the build is pinned to the scope as well as the version.
    deployed_ids: Dict[str, Any] = {}
    for deployment in flyte.deploy(*envs):
        for deployed in deployment.envs.values():
            for task in getattr(deployed, "deployed_entities", []):
                deployed_ids[task.get_name()] = task.deployed_task.task_template.id

    def pin(e: Build) -> Build:
        if e.local is None:
            return e
        tid = deployed_ids.get(e.task.name)
        if tid is None:
            raise RuntimeError(f"build {e.id}: deployed its environment but found no task {e.task.name} in it")
        return dataclasses.replace(
            e, task=TaskRef(name=e.task.name, project=tid.project, domain=tid.domain, version=tid.version)
        )

    graph.edges = [pin(e) for e in graph.edges]


def check_serve(graph: Graph) -> List[str]:
    """A serve step's bound artifacts must hold a File or Dir: an app parameter is a path."""
    from flyte.io import Dir, File

    problems: List[str] = []
    for e in graph.edges:
        if not e.serve:
            continue
        for k, q in e.artifact_inputs.items():
            t = graph.nodes[q.handle.name].type
            if t is not None and not (isinstance(t, type) and issubclass(t, (File, Dir))):
                problems.append(
                    f"serve {e.id}: {k}={q.handle.name} holds {_type_label(t)}; an app parameter takes a File or Dir"
                )
    return problems


def deploy_factory(
    factory: "Factory",
    *,
    dryrun: bool = False,
    version: Optional[str] = None,
    image: Any = None,
    declare_sources: bool = True,
):
    import flyte

    from flyteplugins.union.factory._internal.serve import prepare_serve
    from flyteplugins.union.factory._internal.task import compile_factory, graph_version

    graph = factory.graph_def()
    problems = graph.validate_structure() + check_local_tasks(graph)
    if problems:
        raise FactoryValidationError(problems)  # before any task environment ships
    deploy_local_tasks(graph, dryrun=dryrun)
    # A dry run validates and compiles only; it must not write schemas to the registry.
    graph = resolve_and_validate(graph, declare_sources=declare_sources and not dryrun)
    problems = check_serve(graph)
    if problems:
        raise FactoryValidationError(problems)
    prepare_serve(graph, dryrun=dryrun)
    factory._resolved = graph
    env = compile_factory(graph, image=image)
    ver = version or graph_version(graph, env.image)
    # copy_style="none": the factory task carries everything it needs in its resolver args and image.
    return flyte.deploy(env, dryrun=dryrun, version=ver, copy_style="none")
