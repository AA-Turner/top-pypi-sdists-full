"""The user-facing ``Factory`` object: collect the graph, deploy, materialize."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Mapping, Optional, Sequence, Union

from flyteplugins.union.factory._internal.graph import Build, Graph
from flyteplugins.union.factory._internal.handle import ArtifactHandle
from flyteplugins.union.factory._on import On

_NAME_RE = re.compile(r"^[a-z0-9]+([_-][a-z0-9]+)*$")


class Factory:
    """A set of builds. You can materialize any artifact in it.

    The graph is found by walking back from the artifacts the factory produces, through the
    handles each build was given. Deploying it produces a task; running that task is a
    materialization.

    Example::

        raw_events = factory.source("raw_events", type=File, partitions={"date": factory.Daily, "region": str})
        events = factory.build("events").using(clean, raw=raw_events, min_quality=30)
        daily_report = factory.build("daily_report").using(report, events=events.all("region"))

        analytics = factory.Factory("analytics", daily_report)
        analytics.deploy()
        run = analytics.materialize(daily_report, date="2026-08-01..2026-08-31")
    """

    def __init__(
        self,
        name: str,
        *produces: ArtifactHandle,
        description: str = "",
        project: Optional[str] = None,
        domain: Optional[str] = None,
        triggers: Sequence[On] = (),
    ) -> None:
        if not _NAME_RE.match(name):
            raise ValueError(f"Factory name {name!r} must be lowercase letters, digits, '-' or '_'")
        for h in produces:
            if not isinstance(h, ArtifactHandle):
                raise TypeError(
                    f"Factory({name!r}, ...) takes the artifact handles it produces, "
                    f"as returned by factory.build(...).using(...); got {h!r}"
                )
        self.name = name
        self.produces = list(produces)
        self.description = description
        self.project = project
        self.domain = domain
        self._nodes: Dict[str, ArtifactHandle] = {}
        self._builds: List[Build] = []
        #: The graph as deploy resolved it against the registry and the deployed tasks.
        self._resolved: Optional[Graph] = None
        for h in self.produces:
            self._collect(h)
        self.triggers = list(triggers)
        for t in self.triggers:
            if not isinstance(t, On):
                raise TypeError(f"Factory({name!r}, triggers=...) takes factory.on(...) triggers; got {t!r}")
            for target in t.targets:
                self._collect(target)

    # -- graph discovery ---------------------------------------------------------------

    def _collect(self, handle: ArtifactHandle) -> None:
        """Depth first from a produced artifact: upstream artifacts and builds are added before it."""
        known = self._nodes.get(handle.name)
        if known is not None:
            if known is not handle and (known != handle or known.producer is not handle.producer):
                raise ValueError(f"two different artifacts are both named {handle.name!r}")
            return
        build = handle.producer
        if build is None:
            if not handle.source:
                raise ValueError(f"{handle.name} has no build and is not a factory source")
            self._nodes[handle.name] = handle
            return
        for q in build.artifact_inputs.values():
            self._collect(q.handle)
        if not any(b is build for b in self._builds):
            self._builds.append(build)
        # Every named output of a reachable build is part of the factory, asked for or not.
        for sib in build.handles or [handle]:
            self._nodes.setdefault(sib.name, sib)

    def graph_def(self) -> Graph:
        return Graph(
            name=self.name,
            nodes=dict(self._nodes),
            edges=list(self._builds),
            produces=[h.name for h in self.produces],
            description=self.description,
            project=self.project,
            domain=self.domain,
            triggers=[t.compile(self.produces, self._builds) for t in self.triggers],
        )

    def graph(self) -> str:
        """The definition as Mermaid. After a deploy this is the resolved graph, with the
        dimensions and types the registry supplied for sources."""
        return (self._resolved or self.graph_def()).to_mermaid()

    def validate(self) -> List[str]:
        return self.graph_def().validate_structure()

    # -- deploy ------------------------------------------------------------------------

    def deploy(
        self, *, dryrun: bool = False, version: Optional[str] = None, image: Any = None, declare_sources: bool = True
    ) -> Any:
        """Validate against the registry and the deployed tasks, compile to a task of type ``factory``, register it.

        ``declare_sources`` locks the partition schema of every source and built artifact in the
        registry, an empty one included, unless it is already declared. A version published later
        with other keys is then stored as a mismatch and never read, instead of changing the schema.
        """
        from flyteplugins.union.factory._internal.deploy import deploy_factory

        return deploy_factory(self, dryrun=dryrun, version=version, image=image, declare_sources=declare_sources)

    # -- materialize -------------------------------------------------------------------

    def materialize(
        self,
        target: Union[ArtifactHandle, str],
        *,
        params: Optional[Mapping[str, Mapping[str, Any]]] = None,
        rebuild: Optional[Sequence[Union[str, Any]]] = None,
        rebuild_all: bool = False,
        downstream: bool = False,
        plan_only: bool = False,
        concurrency: int = 0,
        queue: Optional[str] = None,
        versions: Optional[Mapping[str, str]] = None,
        **partitions: Any,
    ) -> Any:
        """Start a materialization run of this factory's task for ``target`` and return the ``flyte.remote.Run``.

        ``queue`` runs the materialization and every build in it on that queue. ``versions`` pins
        sources to artifact versions, e.g. ``versions={"tracks": "v2", "labels": "v1"}``; an
        unpinned source reads its latest version.
        """
        from flyteplugins.union.factory._materialize import materialize as _materialize

        return _materialize(
            self.name,
            target,
            partitions=partitions,
            params=params,
            rebuild=rebuild,
            rebuild_all=rebuild_all,
            downstream=downstream,
            plan_only=plan_only,
            concurrency=concurrency,
            queue=queue,
            versions=versions,
            nodes=self._resolved.nodes if self._resolved else self._nodes,
        )

    def __repr__(self) -> str:
        return f"Factory({self.name!r}, artifacts={list(self._nodes)}, builds={[b.id for b in self._builds]})"
