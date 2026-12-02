from __future__ import annotations

from dataclasses import dataclass
from typing import AsyncIterator

from flyte._initialize import ensure_client, get_client, get_init_config
from flyte.remote._common import ToJSONMixin
from flyte.syncify import syncify
from flyteidl2.common import list_pb2
from flyteidl2.common.identifier_pb2 import ProjectIdentifier
from google.protobuf.timestamp_pb2 import Timestamp

from flyteplugins.union.internal.environment.payload_pb2 import (
    EnvironmentAction,
    EnvironmentClusterStatus,
    EnvironmentClusterSummary,
    EnvironmentId,
    EnvironmentVersionItem,
    GetEnvironmentRequest,
    GetEnvironmentResponse,
    ListEnvironmentsRequest,
    Worker,
    WorkerError,
)
from flyteplugins.union.internal.environment.service_connect import EnvironmentServiceClient
from flyteplugins.union.utils._environment import cluster_state_name, environment_state_name
from flyteplugins.union.utils._format import format_timestamp

# The server caps a page at its own MaxPageSize; asking for more is clamped, not rejected.
_PAGE_SIZE = 100


def _project_id(project: str | None, domain: str | None) -> ProjectIdentifier:
    cfg = get_init_config()
    return ProjectIdentifier(
        organization=cfg.org or "",
        name=project or cfg.project or "",
        domain=domain or cfg.domain or "",
    )


def _service() -> EnvironmentServiceClient:
    ensure_client()
    return EnvironmentServiceClient(**get_client().session_config.connect_kwargs())


@dataclass
class EnvironmentVersion(ToJSONMixin):
    """One environment version as returned by the list call: its summary and per-cluster summaries.

    Versions are independent worker pools; one environment name can have several
    retained versions, each listed separately.
    """

    pb2: EnvironmentVersionItem

    @property
    def id(self) -> EnvironmentId:
        return self.pb2.summary.id

    @property
    def name(self) -> str:
        return self.pb2.summary.id.name

    @property
    def version(self) -> str:
        return self.pb2.summary.id.version

    @property
    def state(self) -> str:
        return environment_state_name(self.pb2.summary.state)

    @property
    def image(self) -> str:
        return self.pb2.summary.image

    @property
    def gpu(self) -> str:
        s = self.pb2.summary
        if not s.HasField("gpu"):
            return ""
        return f"{s.gpu}x {s.gpu_device}" if s.HasField("gpu_device") else str(s.gpu)

    @property
    def replicas(self) -> str:
        """``min-max`` when the pool can scale, else the fixed replica count."""
        scaling = self.pb2.summary.scaling
        if scaling.HasField("min_replicas"):
            return f"{scaling.min_replicas}-{scaling.replicas}"
        return str(scaling.replicas)

    @property
    def cluster_summaries(self) -> list[EnvironmentClusterSummary]:
        return list(self.pb2.cluster_summaries)

    @property
    def worker_count(self) -> int:
        return sum(c.worker_count for c in self.pb2.cluster_summaries)

    @property
    def action_count(self) -> int:
        return sum(c.action_count for c in self.pb2.cluster_summaries)

    @property
    def last_updated(self) -> str:
        latest = max(
            (c.last_updated_at for c in self.pb2.cluster_summaries),
            key=lambda ts: (ts.seconds, ts.nanos),
            default=Timestamp(),
        )
        return format_timestamp(latest)

    @property
    def resources(self) -> str:
        """Primary-container quantities as authored, e.g. ``cpu=2, memory=4Gi, gpu=1x A100``."""
        s = self.pb2.summary
        parts = []
        if s.HasField("cpu"):
            parts.append(f"cpu={s.cpu}")
        if s.HasField("memory"):
            parts.append(f"memory={s.memory}")
        if self.gpu:
            parts.append(f"gpu={self.gpu}")
        return ", ".join(parts)

    def __rich_repr__(self):
        yield "name", self.name
        yield "version", self.version
        yield "state", self.state
        yield "image", self.image
        yield "resources", self.resources
        yield "replicas", self.replicas
        yield "clusters", ", ".join(f"{c.cluster}:{cluster_state_name(c.state)}" for c in self.pb2.cluster_summaries)
        yield "workers", str(self.worker_count)
        yield "updated", self.last_updated


@dataclass
class Environment(ToJSONMixin):
    """One environment version with its full spec, scaling and per-cluster status snapshots.

    Example:
        from flyteplugins.union.remote import Environment

        for v in Environment.listall(project="my-project", domain="development"):
            print(v.name, v.version, v.state)

        env = Environment.get("my-env")  # most recently active version
        for status in env.cluster_statuses:
            print(status.id.cluster, len(status.snapshot.workers))
    """

    pb2: GetEnvironmentResponse

    @property
    def id(self) -> EnvironmentId:
        return self.pb2.environment.id

    @property
    def name(self) -> str:
        return self.id.name

    @property
    def version(self) -> str:
        return self.id.version

    @property
    def state(self) -> str:
        return environment_state_name(self.pb2.state)

    @property
    def spec(self):
        return self.pb2.environment.spec

    @property
    def scaling(self):
        return self.pb2.environment.scaling

    @property
    def cluster_statuses(self) -> list[EnvironmentClusterStatus]:
        return list(self.pb2.cluster_statuses)

    @property
    def workers(self) -> list[tuple[str, Worker]]:
        """Every reported worker as ``(cluster, worker)``."""
        return [(s.id.cluster, w) for s in self.pb2.cluster_statuses for w in s.snapshot.workers]

    @property
    def actions(self) -> list[tuple[str, EnvironmentAction]]:
        """Every reported pending/assigned action as ``(cluster, action)``."""
        return [(s.id.cluster, a) for s in self.pb2.cluster_statuses for a in s.snapshot.actions]

    @property
    def recent_worker_errors(self) -> list[tuple[str, WorkerError]]:
        return [(s.id.cluster, e) for s in self.pb2.cluster_statuses for e in s.snapshot.recent_worker_errors]

    def __rich_repr__(self):
        yield "name", self.name
        yield "version", self.version
        yield "state", self.state
        yield "image", self.spec.image
        yield "clusters", ", ".join(s.id.cluster for s in self.pb2.cluster_statuses)

    @syncify
    @classmethod
    async def listall(
        cls,
        *,
        project: str | None = None,
        domain: str | None = None,
        name: str | None = None,
        limit: int = 100,
    ) -> AsyncIterator[EnvironmentVersion]:
        """List environment versions in a project/domain, most recently active version first per name.

        Args:
            project: Project to list. Defaults to the configured project.
            domain: Domain to list. Defaults to the configured domain.
            name: Only yield versions of this environment name. The server has no
                name filter, so this pages through every environment client-side.
            limit: Maximum number of versions to yield.
        """
        svc = _service()
        project_id = _project_id(project, domain)

        token = ""
        yielded = 0
        while True:
            response = await svc.list_environments(
                ListEnvironmentsRequest(
                    project_id=project_id,
                    request=list_pb2.ListRequest(limit=_PAGE_SIZE, token=token),
                )
            )
            for item in response.environments:
                if name is not None and item.name != name:
                    continue
                for version in item.versions:
                    if yielded >= limit:
                        return
                    yielded += 1
                    yield EnvironmentVersion(pb2=version)
                if name is not None:
                    # Each name appears in exactly one list item.
                    return
            token = response.token
            if not token:
                return

    @syncify
    @classmethod
    async def get(
        cls,
        name: str,
        *,
        version: str | None = None,
        project: str | None = None,
        domain: str | None = None,
    ) -> Environment:
        """Get one environment version with its full per-cluster status.

        Args:
            name: Environment name.
            version: Version to get. Defaults to the name's most recently active version.
            project: Project of the environment. Defaults to the configured project.
            domain: Domain of the environment. Defaults to the configured domain.

        Raises:
            ValueError: No version is given and no environment with this name exists.
        """
        if version is None:
            latest = None
            async for v in cls.listall.aio(project=project, domain=domain, name=name, limit=1):
                latest = v
            if latest is None:
                raise ValueError(f"environment {name!r} not found")
            version = latest.version

        project_id = _project_id(project, domain)
        response = await _service().get_environment(
            GetEnvironmentRequest(
                id=EnvironmentId(
                    organization=project_id.organization,
                    project=project_id.name,
                    domain=project_id.domain,
                    name=name,
                    version=version,
                )
            )
        )
        return cls(pb2=response)
