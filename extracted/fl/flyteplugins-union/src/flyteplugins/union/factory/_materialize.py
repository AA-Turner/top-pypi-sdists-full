"""Starting a materialization: a run of the factory task."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Mapping, Optional, Sequence, Union

from flyteplugins.union.factory._internal.handle import ArtifactHandle
from flyteplugins.union.factory._internal.partitions import format_value, k8s_label
from flyteplugins.union.factory._internal.task import factory_task_name, graph_from_task_details


def materialize(
    factory_name: str,
    target: Union[ArtifactHandle, str],
    *,
    partitions: Mapping[str, Any],
    params: Optional[Mapping[str, Mapping[str, Any]]] = None,
    rebuild: Optional[Sequence[Any]] = None,
    rebuild_all: bool = False,
    downstream: bool = False,
    plan_only: bool = False,
    concurrency: int = 0,
    queue: Optional[str] = None,
    versions: Optional[Mapping[str, str]] = None,
    nodes: Optional[Mapping[str, ArtifactHandle]] = None,
    project: Optional[str] = None,
    domain: Optional[str] = None,
    run_name: Optional[str] = None,
):
    """Start a run of ``<factory>.materialize`` and return the ``flyte.remote.Run``.

    ``queue`` puts the materialization run and every build it makes on that queue. ``versions``
    pins artifacts to versions (``{"tracks": "v2"}``): a source is read at that version instead of
    its latest, and a built artifact is read at that version instead of being built, which is how an
    endpoint is rolled back.
    """
    import flyte
    from flyte.remote import Task

    target_name = target.name if isinstance(target, ArtifactHandle) else target
    ref = Task.get(factory_task_name(factory_name), project=project, domain=domain, auto_version="latest")
    if nodes is None:
        nodes = graph_from_task_details(ref.fetch()).nodes
    if target_name not in nodes:
        raise ValueError(f"{target_name} is not an artifact of factory {factory_name}; nodes: {list(nodes)}")
    # A graph built in this process has not read its sources' dimensions from the registry yet;
    # only a resolved one (the deployed task's, or after deploy) can say which dimensions exist.
    resolved = not any(getattr(h, "registry", False) for h in nodes.values())
    dims = {d for h in nodes.values() for d in h.dims}
    unknown = sorted(d for d in partitions if d not in dims) if resolved else []
    if unknown:
        if not dims:
            raise ValueError(
                f"factory {factory_name} has no partitions, so --partition {unknown} does not apply; "
                f"choose source versions with --version instead"
            )
        raise ValueError(f"{unknown} are not partition dimensions of factory {factory_name}; it has {sorted(dims)}")
    not_artifacts = sorted(n for n in (versions or {}) if n not in nodes or nodes[n].endpoint)
    if not_artifacts:
        names = sorted(n for n, h in nodes.items() if not h.endpoint)
        raise ValueError(f"only artifacts can be pinned to a version; {not_artifacts} are not (artifacts: {names})")
    inputs = request_inputs(
        target_name,
        partitions,
        nodes,
        params=params,
        rebuild=rebuild,
        rebuild_all=rebuild_all,
        downstream=downstream,
        plan_only=plan_only,
        concurrency=concurrency,
        queue=queue,
        versions=versions,
    )
    labels = {
        "factory": k8s_label(factory_name),
        "target": k8s_label(target_name),
        "partitions": k8s_label(_short(json.loads(inputs["partitions"]))),
    }
    if plan_only:
        labels["plan_only"] = "true"
    if versions:
        labels["versions"] = k8s_label(" ".join(f"{k}={v}" for k, v in sorted(versions.items()))[:60])
    runner = flyte.with_runcontext(name=run_name, labels=labels, project=project, domain=domain, queue=queue)
    return runner.run(ref, **inputs)


def _short(parts: Dict[str, Any]) -> str:
    items: List[str] = []
    for k, v in parts.items():
        s = ",".join(map(str, v)) if isinstance(v, list) else str(v)
        items.append(f"{k}={s}")
    out = " ".join(items)
    return out[:60]


def request_inputs(
    target: str,
    partitions: Mapping[str, Any],
    nodes: Mapping[str, ArtifactHandle],
    *,
    params: Optional[Mapping[str, Mapping[str, Any]]] = None,
    rebuild: Optional[Sequence[Any]] = None,
    rebuild_all: bool = False,
    downstream: bool = False,
    plan_only: bool = False,
    concurrency: int = 0,
    queue: Optional[str] = None,
    versions: Optional[Mapping[str, str]] = None,
) -> Dict[str, Any]:
    """The factory task's inputs for one request, JSON-encoded where the task takes strings.

    Selector strings (``2026-08-01..2026-08-31``, ``us,eu``, ``*``) pass through for the driver
    to expand; dates and other Python values become canonical strings here.
    """
    dims = nodes[target].partitions if target in nodes else {}

    def canonical(k: str, x: Any) -> Any:
        return x if isinstance(x, str) else format_value(dims[k], x) if k in dims else str(x)

    parts = {
        k: [canonical(k, x) for x in v] if isinstance(v, (list, tuple)) else canonical(k, v)
        for k, v in partitions.items()
    }
    rebuild_names = ["*"] if rebuild_all else [getattr(r, "name", r) for r in (rebuild or [])]
    inputs: Dict[str, Any] = {
        "target": target,
        "partitions": json.dumps(parts),
        "params": json.dumps({k: dict(v) for k, v in (params or {}).items()}),
        "rebuild": json.dumps(rebuild_names),
        "downstream": bool(downstream),
        "plan_only": bool(plan_only),
        "concurrency": int(concurrency or 0),
        "queue": queue or "",
    }
    # Only sent when used, so a factory deployed before version pinning still accepts the request.
    if versions:
        inputs["versions"] = json.dumps({k: str(v) for k, v in versions.items()})
    return inputs
