"""The factory task body: plan, then call each build once per partition.

One run of this task is one materialization, and every build instance is a child action in it.
The driver never writes to the artifact registry. Before calling a build's task it declares which
outputs are artifacts (`flyte.artifacts.produces`); the platform publishes them from the action's
outputs and records that action as the source. The driver then reads back the version that holds
each output, so downstream builds receive registry artifacts. Reuse is the task cache: a call whose
version and inputs match a prior call returns the prior output without a pod, and its artifact is
the one published the first time. The driver holds no data and runs no user code.
"""

from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
import logging
import typing
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Dict, List, Mapping, Optional, Set, Tuple

import flyte
import flyte.artifacts
import flyte.errors
from flyte.remote import Artifact

from flyteplugins.union.factory._build import PER_ACTION_RUNCONTEXT, SKIP
from flyteplugins.union.factory._internal.graph import (
    TIME_INPUT,
    TRIGGER_INPUT,
    Build,
    Graph,
    partition_input,
)
from flyteplugins.union.factory._internal.partitions import (
    CONSUMED_ATTR_PREFIX,
    FACTORY_ATTR,
    MATERIALIZATION_ATTR,
    describe_dimensions,
    dimensions_from_schema,
    parse_value,
    schema_difference,
    to_sdk_partitions,
)
from flyteplugins.union.factory._internal.planner import Instance, Plan, build_plan, upstream_ids
from flyteplugins.union.factory._internal.registry import (
    existing_by_range,
    observed_values,
    pinned_version,
    published,
    schema_mismatch,
    source_schema,
    version_key,
)

logger = logging.getLogger("flyte.factory")

DEFAULT_CONCURRENCY = 8

#: Default of the ``at`` inputs a trigger fills: "not set". A plain ``datetime``, not Optional,
#: because a trigger can only bind a partition or its fire time to a simple str or datetime input.
UNSET_TIME = datetime(1970, 1, 1, tzinfo=timezone.utc)


def _scope() -> Tuple[str, str]:
    from flyte._initialize import get_init_config

    cfg = get_init_config()
    a = flyte.ctx().action if flyte.ctx() else None
    project = (a.project if a and a.project else None) or cfg.project or ""
    domain = (a.domain if a and a.domain else None) or cfg.domain or ""
    return project, domain


def _describe_error(e: BaseException) -> str:
    """Error type and message for the plan; the full traceback goes to the log."""
    return f"{type(e).__name__}: {e}"[:1000]


def make_materialize(graph: Graph) -> Callable[..., Awaitable[str]]:
    """Return the task function for ``graph``. Its name is fixed so the task is ``<factory>.materialize``."""

    async def materialize(
        target: str,
        partitions: str = "{}",
        params: str = "{}",
        rebuild: str = "[]",
        downstream: bool = False,
        plan_only: bool = False,
        concurrency: int = 0,
        queue: str = "",
        versions: str = "{}",
        **event: Any,
    ) -> str:
        """Materialize ``target`` for the given partitions and return the plan with results as JSON.

        ``queue`` runs every build on that queue, whatever its own runcontext says. ``versions``
        pins artifacts to versions (a JSON map of artifact name to version). A factory with
        triggers also takes ``trigger`` and the ``at`` inputs its triggers fill.
        """
        fired = event.get(TRIGGER_INPUT)
        parts = json.loads(partitions or "{}") or (trigger_partitions(graph, fired, target, event) if fired else {})
        if fired:
            logger.info("factory %s: trigger %s materializes %s %s", graph.name, fired, target, parts)
        driver = _Driver(
            graph=graph,
            target=target,
            partitions=parts,
            params=json.loads(params or "{}"),
            rebuild=set(json.loads(rebuild or "[]")),
            downstream=downstream,
            plan_only=plan_only,
            concurrency=concurrency or DEFAULT_CONCURRENCY,
            queue=queue,
            versions=json.loads(versions or "{}"),
        )
        return await driver.run()

    # The task's inputs are the signature without **event, plus, for a factory with triggers, the
    # inputs its triggers fill. Only then: a factory without triggers keeps exactly its old interface.
    params = [p for p in inspect.signature(materialize).parameters.values() if p.kind is not p.VAR_KEYWORD]
    hints = typing.get_type_hints(materialize)
    hints.pop("event", None)
    for name, t, default in trigger_inputs(graph):
        params.append(inspect.Parameter(name, inspect.Parameter.POSITIONAL_OR_KEYWORD, default=default, annotation=t))
        hints[name] = t
    setattr(materialize, "__signature__", inspect.Signature(params, return_annotation=str))
    materialize.__annotations__ = hints
    materialize.__name__ = "materialize"
    materialize.__qualname__ = "materialize"
    # The task's short description in the console is the function docstring; make it the factory's.
    products = ", ".join(graph.produces) or "its artifacts"
    materialize.__doc__ = graph.description or f"Factory {graph.name}: materializes {products} on demand."
    return materialize


def trigger_inputs(graph: Graph) -> List[Tuple[str, Any, Any]]:
    """``(name, type, default)`` of the inputs a factory's triggers fill; none without triggers."""
    from flyteplugins.union.factory._granularity import _Granularity

    if not graph.triggers:
        return []
    out: List[Tuple[str, Any, Any]] = [(TRIGGER_INPUT, str, ""), (TIME_INPUT, datetime, UNSET_TIME)]
    seen = set()
    for t in graph.triggers:
        if t.kind != "source" or t.source not in graph.nodes:
            continue
        for d, dt in graph.nodes[t.source].partitions.items():
            if d not in seen:
                seen.add(d)
                timed = isinstance(dt, _Granularity)
                out.append((partition_input(d), datetime if timed else str, UNSET_TIME if timed else ""))
    return out


def trigger_partitions(graph: Graph, trigger: str, target: str, event: Mapping[str, Any]) -> Dict[str, Any]:
    """The partitions a fired trigger materializes for ``target``.

    A source event: the new version's value on each dimension the target shares with the source,
    and every known value (``*``) on the rest. A schedule: the fire time in the schedule's timezone,
    moved back by the trigger's lag, on the target's time dimension, and every known value on the
    rest. A cron that fires at 22:00 in Los Angeles materializes that day, not the next UTC day.
    """
    from zoneinfo import ZoneInfo

    from flyteplugins.union.factory._granularity import _Granularity
    from flyteplugins.union.factory._internal.partitions import format_value
    from flyteplugins.union.factory._internal.planner import EVERY

    spec = next((t for t in graph.triggers if t.name == trigger), None)
    if spec is None:
        raise ValueError(f"factory {graph.name} has no trigger {trigger!r}")
    dims = graph.nodes[target].partitions
    parts: Dict[str, Any] = {}
    for d, dt in dims.items():
        if spec.kind == "source":
            v = event.get(partition_input(d))
            given = v not in (None, "", UNSET_TIME)
            parts[d] = format_value(dt, v) if given else EVERY
        elif isinstance(dt, _Granularity):
            at = event.get(TIME_INPUT)
            if not isinstance(at, datetime) or at == UNSET_TIME:
                raise ValueError(f"trigger {trigger} fired without a time")
            # Partitions are named in UTC, so the local wall-clock time names the local day.
            at = at.astimezone(ZoneInfo(spec.timezone or "UTC")).replace(tzinfo=None)
            if spec.lag is not None:
                at -= spec.lag.delta
            parts[d] = format_value(dt, at)
        else:
            parts[d] = EVERY
    return parts


class _Driver:
    def __init__(
        self,
        *,
        graph: Graph,
        target: str,
        partitions: Mapping[str, Any],
        params: Mapping[str, Mapping[str, Any]],
        rebuild: set,
        downstream: bool,
        plan_only: bool,
        concurrency: int,
        queue: str = "",
        versions: Optional[Mapping[str, str]] = None,
    ) -> None:
        self.graph = graph
        self.target = target
        self.partitions = partitions
        self.params = params
        self.rebuild = rebuild
        self.rebuild_all = "*" in rebuild
        self.downstream = downstream
        self.plan_only = plan_only
        self.concurrency = concurrency
        self.queue = queue
        #: artifact name -> the version to read instead of the latest (a source) or of building it
        self.versions = dict(versions or {})
        not_artifacts = sorted(n for n in self.versions if n not in graph.nodes or graph.nodes[n].endpoint)
        if not_artifacts:
            names = sorted(n for n, h in graph.nodes.items() if not h.endpoint)
            raise ValueError(f"only artifacts can be pinned to a version; {not_artifacts} are not (artifacts: {names})")
        self.project, self.domain = _scope()
        ctx = flyte.ctx()
        self.run_name = (ctx.action.run_name if ctx and ctx.action else None) or "local"
        self.factory_version = (ctx.version if ctx else "") or ""
        self.artifacts: Dict[str, Artifact] = {}  # instance id -> the version it resolved to
        #: instance id -> the latest version the registry had before this run
        self._existing: Dict[str, Artifact] = {}
        #: (artifact, fixed dims, dim) -> observed values; the planner asks once per instance
        self._observed_cache: Dict[Tuple[str, Tuple[Tuple[str, str], ...], str], List[str]] = {}
        self._task_cache: Dict[Tuple[str, str, str, str], Any] = {}
        #: (build id, partition key) -> the one task call its sibling outputs share
        self._calls: Dict[Tuple[str, str], "asyncio.Future[Any]"] = {}

    # -- scope helpers -----------------------------------------------------------------

    def _node_scope(self, artifact: str) -> Tuple[str, str]:
        h = self.graph.nodes[artifact]
        return h.project or self.graph.project or self.project, h.domain or self.graph.domain or self.domain

    def _observed(self, name: str, fixed: Mapping[str, str], dim: str) -> List[str]:
        key = (name, tuple(sorted(fixed.items())), dim)
        cached = self._observed_cache.get(key)
        if cached is not None:
            return list(cached)
        project, domain = self._node_scope(name)
        handle = self.graph.nodes[name]
        # Sync bridge: the planner is synchronous; syncify runs the coroutine on the SDK's loop thread.
        from flyte.syncify import syncify

        values = list(syncify(observed_values)(handle, fixed, dim, project=project, domain=domain))  # type: ignore[misc]
        self._observed_cache[key] = values
        return list(values)

    # -- main --------------------------------------------------------------------------

    async def run(self) -> str:
        plan = build_plan(self.graph, self.target, self.partitions, self._observed, downstream=self.downstream)
        logger.info("factory %s: %d instances across %s", self.graph.name, len(plan.instances), plan.order)

        # Decide what is not needed before asking the registry anything: a superseded endpoint
        # partition, or what only a pinned artifact would have read, is neither probed nor built.
        self._newest_endpoint_only(plan)
        self._skip_unneeded(plan)
        await self._check_sources(plan)
        self._check_pins(plan)
        await self._probe(plan)
        if self.plan_only:
            return json.dumps(plan.to_dict())

        # A source partition the registry lacks blocks only what depends on it; the rest is built.
        sem = asyncio.Semaphore(max(1, self.concurrency))
        for node in plan.order:
            todo = [i for i in plan.by_node(node) if i.state == "pending"]
            if not todo:
                continue
            with flyte.group(node):
                await asyncio.gather(*(self._run_instance(plan, inst, sem) for inst in todo))
        result = json.dumps(plan.to_dict())
        by_state: Dict[str, List[Instance]] = {}
        for i in plan.instances.values():
            by_state.setdefault(i.state, []).append(i)
        failed, blocked, missing = by_state.get("failed", []), by_state.get("blocked", []), by_state.get("missing", [])
        if failed or blocked or missing:
            # The plan is the run's only record of what happened, so log it before failing the run.
            logger.error("factory %s: plan with problems: %s", self.graph.name, result)
            summary = f"{len(by_state.get('built', []))} built, {len(by_state.get('reused', []))} reused"
            for label, group in (("failed", failed), ("blocked", blocked)):
                if group:
                    summary += f", {len(group)} {label}"
            if missing:
                summary += f", {len(missing)} source partition(s) not in the registry"
            lines = [summary]
            lines += [f"{i.id}: {i.reason}" for i in failed[:5]]
            if missing:
                gaps = ", ".join(i.id for i in missing[:12]) + (", ..." if len(missing) > 12 else "")
                lines.append(f"Missing: {gaps}")
                # A pinned version that is absent or in the wrong partition says why; "not in registry" is implied.
                lines += [f"{i.id}: {i.reason}" for i in missing if i.reason != "not in registry"][:5]
            raise flyte.errors.RuntimeUserError(
                "MaterializationFailed" if failed else "MaterializationIncomplete", ". ".join(lines)
            )
        return result

    async def _check_sources(self, plan: Plan) -> None:
        """Fail early when a source's partitions in the registry differ from what the factory was deployed with.

        The plan, and every built artifact's dimensions, follow from the sources' schemas at deploy.
        A source whose schema changed since would otherwise surface as every instance "missing".
        """
        sources = [
            n for n in plan.order if self.graph.nodes[n].source and any(i.state != "skipped" for i in plan.by_node(n))
        ]

        async def one(name: str):
            project, domain = self._node_scope(name)
            return name, await source_schema(self.graph.nodes[name], project=project, domain=domain)

        changed = []
        for name, schema in await asyncio.gather(*(one(n) for n in sources)):
            if schema is None:  # nothing published or declared yet: the probe reports it missing
                continue
            if schema_difference(self.graph.nodes[name].partitions, schema):
                deployed = describe_dimensions(self.graph.nodes[name].partitions)
                now = describe_dimensions(dimensions_from_schema(schema))
                changed.append(f"source {name} was deployed with {deployed} but the registry now has {now}")
        if changed:
            raise flyte.errors.RuntimeUserError(
                "SourceSchemaChanged", "; ".join(changed) + ". Redeploy the factory to pick up the change"
            )

    def _skip_unneeded(self, plan: Plan) -> None:
        """Skip what nothing this run makes reads.

        A pinned built artifact is read, not built, so nothing upstream of it is needed for it; and a
        superseded endpoint partition is not deployed, so neither is what only it would read. Runs
        before the registry is probed, so such a source partition is neither looked up nor reported
        missing. A downstream walk asked for more than the target's inputs, so it keeps everything.
        """
        if self.downstream:
            return
        needed: Set[str] = set()
        stack = [i.id for i in plan.instances.values() if i.artifact == plan.target and i.state != "skipped"]
        while stack:
            iid = stack.pop()
            if iid in needed:
                continue
            needed.add(iid)
            inst = plan.instances[iid]
            if inst.artifact in self.versions:
                continue
            stack.extend(upstream_ids(inst))
        for inst in plan.instances.values():
            if inst.id not in needed and inst.state != "skipped":
                inst.state = "skipped"
                inst.reason = "not needed: nothing this run makes reads it (what did is pinned or superseded)"

    def _newest_endpoint_only(self, plan: Plan) -> None:
        """An endpoint is one app. Of the partitions a request covers, only the newest is deployed.

        Deploy allows an endpoint at most one dimension, a time, so "newest" is its latest value.
        """
        for node in plan.order:
            handle = self.graph.nodes[node]
            if not handle.endpoint or not handle.partitions:
                continue
            ((dim, dt),) = handle.partitions.items()
            pending = sorted(
                (i for i in plan.by_node(node) if i.state == "pending"), key=lambda i: parse_value(dt, i.values[dim])
            )
            for inst in pending[:-1]:
                inst.state = "skipped"
                inst.reason = f"superseded: an endpoint serves one partition, the newest requested ({pending[-1].key})"

    def _check_pins(self, plan: Plan) -> None:
        """A version belongs to one partition, so a pinned artifact can serve only one instance."""
        wide = []
        for node, version in sorted(self.versions.items()):
            instances = [i for i in plan.by_node(node) if i.state != "skipped"]
            if len(instances) > 1:
                keys = ", ".join(i.key for i in instances[:3]) + (", ..." if len(instances) > 3 else "")
                wide.append(
                    f"{node} is pinned to {version}, but this run reads {len(instances)} of its partitions ({keys})"
                )
        if wide:
            raise flyte.errors.RuntimeUserError(
                "PinnedSourceTooWide",
                "; ".join(wide) + ". A version is one partition: narrow --partition to a single one, or drop the pin",
            )

    async def _probe(self, plan: Plan) -> None:
        """One registry query per node: which of the planned partitions already have a version.

        Sources become present or missing. Built nodes remember what exists, so a build that turns
        out to be a cache hit is reported as reused; in plan-only mode they are reported as
        existing or missing.
        """
        for node in plan.order:
            instances = [i for i in plan.by_node(node) if i.state != "skipped"]
            if not instances:
                continue
            handle = self.graph.nodes[node]
            if handle.endpoint:
                continue  # an app, not a registry artifact
            project, domain = self._node_scope(node)
            selector = {d: sorted({i.values[d] for i in instances}) for d in handle.dims}
            wanted = {i.key for i in instances}
            if node in self.versions:
                # A pinned source: exactly that version, for the partitions it belongs to.
                pinned = await pinned_version(handle, self.versions[node], project=project, domain=domain)
                key = version_key(handle, pinned) if pinned is not None else None
                for inst in instances:
                    if pinned is not None and key == inst.key:
                        self.artifacts[inst.id] = pinned
                        inst.version = pinned.version
                        inst.reason = f"pinned to version {pinned.version}"
                        if not handle.source:
                            inst.state = "pinned"
                    else:
                        inst.state = "missing"
                        if pinned is None:
                            inst.reason = f"pinned version {self.versions[node]} not in registry"
                        elif key is None:
                            inst.reason = f"pinned {schema_mismatch(handle, pinned)}"
                        else:
                            inst.reason = f"pinned version {self.versions[node]} is partition {key}, not {inst.key}"
                continue
            found = await existing_by_range(handle, selector, wanted, project=project, domain=domain)
            for inst in instances:
                a = found.get(inst.key)
                if a is not None:
                    self._existing[inst.id] = a
                if inst.state == "source":
                    if a is None:
                        inst.state = "missing"
                        inst.reason = "not in registry"
                    else:
                        self.artifacts[inst.id] = a
                        inst.version = a.version
                        inst.reason = "present in registry"
                elif inst.state == "pending" and self.plan_only:
                    if a is None:
                        inst.state = "missing"
                        inst.reason = "no published version; will build"
                    else:
                        inst.state = "existing"
                        inst.version = a.version
                        inst.reason = "published version exists; reuse decided by the cache at run time"

    # -- one instance ------------------------------------------------------------------

    async def _run_instance(self, plan: Plan, inst: Instance, sem: asyncio.Semaphore) -> None:
        # Nodes run in dependency order, so a failed or missing upstream blocks everything downstream of it here.
        bad = [
            plan.instances[u] for u in upstream_ids(inst) if plan.instances[u].state in ("failed", "blocked", "missing")
        ]
        if bad:
            inst.state = "blocked"
            inst.reason = f"upstream {bad[0].state}: {bad[0].id}" + (f" (+{len(bad) - 1} more)" if len(bad) > 1 else "")
            return
        edge = self.graph.producer_of(inst.artifact)
        assert edge is not None
        async with sem:
            try:
                if edge.serve:
                    await self._serve(plan, inst, edge)
                    return
                version = await self._call_once(plan, inst, edge)
                await self._record(inst, version)
            except Exception as e:
                logger.exception("factory %s: %s failed", self.graph.name, inst.id)
                inst.state = "failed"
                inst.reason = _describe_error(e)

    async def _call_once(self, plan: Plan, inst: Instance, edge: Build) -> str:
        """Call the build's task for this partition, once, however many of its outputs are artifacts."""
        key = (edge.id, inst.key)
        if key not in self._calls:

            async def call() -> str:
                kwargs, upstream = await self._resolve_inputs(plan, inst, edge)
                return await self._call_edge(inst, edge, kwargs, upstream)

            self._calls[key] = asyncio.ensure_future(call())
        return await self._calls[key]

    async def _resolve_inputs(
        self, plan: Plan, inst: Instance, edge: Build
    ) -> Tuple[Dict[str, Any], Dict[str, List[Artifact]]]:
        """The task's arguments, and per artifact argument the registry artifacts it reads."""
        kwargs: Dict[str, Any] = {}
        upstream: Dict[str, List[Artifact]] = {}
        for param, ids in inst.inputs.items():
            ups = [plan.instances[i] for i in ids]
            arts = [self.artifacts[u.id] for u in ups]
            up_type = self.graph.nodes[ups[0].artifact].type if ups else None
            values = [await a.to_python(up_type) for a in arts]
            kwargs[param] = values if inst.is_list_input.get(param) else values[0]
            upstream[param] = arts
        for param, dim in edge.partition_inputs.items():
            kwargs[param] = parse_value(self.graph.nodes[inst.artifact].partitions[dim], inst.values[dim])
        for k, v in edge.constants.items():
            kwargs.setdefault(k, v)
        # Overrides may name the build by task or by any artifact it makes; the artifact name wins.
        for name in (edge.task.name, *edge.artifacts):
            for k, v in dict(self.params.get(name, {})).items():
                kwargs[k] = v
        return kwargs, upstream

    async def _task_ref(self, edge: Build):
        key = (edge.task.name, edge.task.project or "", edge.task.domain or "", edge.task.version or "")
        if key in self._task_cache:
            return self._task_cache[key]
        ref = edge.task.remote(
            edge.task.project or self.graph.project or self.project,
            edge.task.domain or self.graph.domain or self.domain,
        )
        details = await ref.fetch.aio()
        self._task_cache[key] = (ref, details)
        return self._task_cache[key]

    async def _call_edge(
        self, inst: Instance, edge: Build, kwargs: Dict[str, Any], upstream: Dict[str, List[Artifact]]
    ) -> str:
        """Call the build's task as a child action with its named outputs declared as artifacts.

        Returns the version the call's artifacts are published under.
        """
        ref, details = await self._task_ref(edge)
        unknown = sorted(set(kwargs) - set(details.interface.inputs))
        if unknown:
            raise ValueError(
                f"{edge.task.name} has no parameter {unknown}; parameters are {sorted(details.interface.inputs)}"
            )
        salt = self.run_name if (self.rebuild_all or edge.answers_to(self.rebuild)) else ""
        trackers = {k: [a.tracker for a in arts] for k, arts in upstream.items()}
        version = _version(edge, inst.values, code_version(details), trackers, kwargs, salt)
        # The cache is keyed on the declared version, so a cache hit re-publishes exactly the
        # declaration of the call it reused: same version, same names, same partition.
        cache = flyte.Cache(behavior="override", version_override=f"factory-{version}", serialize=True)
        rc = {k: v for k, v in dict(edge.runcontext).items() if k in PER_ACTION_RUNCONTEXT}
        if self.queue:
            rc["queue"] = self.queue  # the request's queue wins over the build's own
        callee = await ref.override.aio(cache=cache, produces_artifacts=True, **rc)
        # TODO(factory): an edge whose runcontext needs a run of its own -- another project or
        # domain, or run-level settings such as labels, notifications or max_action_concurrency --
        # should launch one here instead of a child action. Deploy rejects those keys until then.
        slots = list(details.interface.outputs)
        with flyte.artifacts.produces(**self._declarations(inst, edge, slots, upstream, version)):
            await callee(**kwargs)
        return version

    def _declarations(
        self, inst: Instance, edge: Build, slots: List[str], upstream: Mapping[str, List[Artifact]], version: str
    ) -> Dict[str, flyte.artifacts.Metadata]:
        """One artifact declaration per named output of the build, keyed by the task's output slot."""
        attrs = {
            FACTORY_ATTR: f"{self.graph.name}@{self.factory_version}" if self.factory_version else self.graph.name,
            MATERIALIZATION_ATTR: self.run_name,
        }
        for param, arts in upstream.items():
            trackers = [a.tracker for a in arts]
            attrs[CONSUMED_ATTR_PREFIX + param] = (
                ",".join(trackers) if len(trackers) <= 8 else f"{len(trackers)} versions"
            )
        # Lineage: every version read, when the registry's cap allows; the attrs above always name them.
        read = [a.artifact_version_id for arts in upstream.values() for a in arts]
        parents = tuple(read) if 0 < len(read) <= flyte.artifacts.MAX_PARENTS else None
        declarations = {}
        for slot, name in zip(slots, edge.outputs):
            if name == SKIP:
                continue
            handle = self.graph.nodes[name]
            declarations[slot] = flyte.artifacts.Metadata(
                name=name,
                version=version,
                partitions=to_sdk_partitions(handle, inst.values) or None,
                description=handle.description or None,
                kind=handle.kind,  # type: ignore[arg-type]
                attrs=attrs,
                parents=parents,
            )
        return declarations

    async def _serve(self, plan: Plan, inst: Instance, edge: Build) -> None:
        """Deploy the step's app with each bound parameter set to the artifact version it resolved."""
        from flyteplugins.union.factory._internal.serve import check_serving, current, deploy, patched_app

        assert edge.app is not None
        values: Dict[str, str] = {}
        ids: Dict[str, Any] = {}
        served: List[str] = []
        for param, up in inst.inputs.items():
            art = self.artifacts[up[0]]
            why = check_serving(edge.app, art, param)
            if why:
                raise ValueError(why)
            node = self.graph.nodes[plan.instances[up[0]].artifact]
            values[param] = str((await art.to_python(node.type)).path)
            ids[param] = art.artifact_version_id
            served.append(f"{param}={art.name}@{art.version}")
        app = patched_app(edge.app, values, ids)
        before = await current(app)
        newer = None if before is None or self._pinned_input(plan, inst) else await self._serves_newer(inst, before)
        if newer:
            inst.state = "skipped"
            inst.reason = (
                f"not deployed: the app serves {newer}, newer than {inst.key}; "
                f"to roll back, pin what it serves with --version"
            )
            return

        async def deploy_app(name: str, serves: str) -> str:
            deployed, changed = await deploy(app, before)
            return json.dumps({"url": deployed.url, "revision": deployed.revision, "changed": changed})

        # A trace records the deploy as an action in the run, under the endpoint's group, with its
        # inputs (what it serves) and output (URL and revision). It is named for the app.
        deploy_app.__name__ = deploy_app.__qualname__ = f"serve_{edge.app.name.replace('-', '_')}"
        out = json.loads(await flyte.trace(deploy_app)(edge.app.name, " ".join(sorted(served))))
        inst.version = f"rev {out['revision']}"
        inst.state = "built" if out["changed"] else "reused"
        what = "deployed" if out["changed"] else "unchanged"
        inst.reason = f"{what}: {out['url'] or edge.app.name} serves {', '.join(sorted(served))}"

    def _pinned_input(self, plan: Plan, inst: Instance) -> bool:
        """Whether a person pinned what this endpoint serves: then an older partition is intended."""
        return any(plan.instances[u].artifact in self.versions for ids in inst.inputs.values() for u in ids)

    async def _serves_newer(self, inst: Instance, app: Any) -> Optional[str]:
        """What the deployed app serves, when that is a later partition than ``inst``; else None.

        A backfill, or a trigger for a partition that arrived late, must not replace the model the
        app serves with an older one.
        """
        from flyteplugins.union.factory._internal.partitions import from_sdk_partitions
        from flyteplugins.union.factory._internal.serve import served_versions

        endpoint = self.graph.nodes[inst.artifact]
        if not endpoint.partitions:
            return None
        ((dim, dt),) = endpoint.partitions.items()
        mine = parse_value(dt, inst.values[dim])
        for name, version in served_versions(app).values():
            handle = self.graph.nodes.get(name)
            if handle is None or dim not in handle.partitions:
                continue
            project, domain = self._node_scope(name)
            art = await pinned_version(handle, version, project=project, domain=domain)
            value = from_sdk_partitions(handle, art.partitions).get(dim) if art is not None else None
            if value and parse_value(dt, value) > mine:
                return f"{name}@{version} ({dim}={value})"
        return None

    async def _record(self, inst: Instance, version: str) -> None:
        """Wait for the version the build call declared, and note on the plan whether it was reused."""
        project, domain = self._node_scope(inst.artifact)
        art = await published(self.graph.nodes[inst.artifact], version, project=project, domain=domain)
        self.artifacts[inst.id] = art
        inst.version = version
        # The action that produced it, as the platform recorded it. A version another run produced
        # means this call was a cache hit.
        source = art.pb2.spec.source
        if source.HasField("task_action"):
            inst.run = source.task_action.action.run.name
            inst.action = source.task_action.action.name
        reused = bool(inst.run) and inst.run != self.run_name
        inst.state = "reused" if reused else "built"
        inst.reason = "cache hit; reused the published version" if reused else "built and published"


def code_version(details: Any) -> str:
    """What decides whether a task's code changed: its cache version, else its task version.

    A task version changes whenever anything in its deploy changes, such as another module in the
    same code bundle. A cached task's cache version (``cache="auto"`` hashes the function's source)
    changes only when the task itself does, and it is what Flyte's own cache keys on. Using it means
    redeploying a factory with an unrelated edit rebuilds nothing.
    """
    meta = details.pb2.spec.task_template.metadata
    return (meta.discovery_version if meta.discoverable else "") or details.version


def _version(
    edge: Build,
    partition: Mapping[str, str],
    task_version: str,
    upstream: Mapping[str, List[str]],
    kwargs: Mapping[str, Any],
    salt: str,
) -> str:
    """The version a build call publishes its artifacts under.

    Derived from what decides the call's output -- the task version, the upstream versions it
    reads, its other arguments, the partition, and a rebuild salt -- so the same call made again
    (a cache hit, which re-publishes the declarations of the call it reused) names the same
    version, and publishing it again is a no-op. A version that depended on the run instead would
    add a new copy of every reused artifact on every materialization, and give downstream builds new
    inputs that miss the cache.
    """
    identity = {
        "build": edge.id,
        "outputs": list(edge.outputs),
        "task": task_version,
        "partition": dict(partition),
        "upstream": {k: list(v) for k, v in upstream.items()},
        "args": {k: v for k, v in kwargs.items() if k not in upstream},
        "salt": salt,
    }
    return hashlib.sha256(json.dumps(identity, sort_keys=True, default=str).encode()).hexdigest()[:32]


__all__ = ["make_materialize"]
