from __future__ import annotations

from dataclasses import dataclass
from typing import AsyncIterator

from flyte._initialize import ensure_client, get_client, get_init_config
from flyte.remote._common import ToJSONMixin
from flyte.syncify import syncify

from flyteplugins.union.internal.clusterpool.clusterpool_connect import ClusterPoolServiceClient
from flyteplugins.union.internal.clusterpool.payload_pb2 import ClusterPool as ClusterPoolPb2
from flyteplugins.union.internal.clusterpool.payload_pb2 import (
    CreateRequest,
    DeleteRequest,
    GetRequest,
    ListRequest,
    UndeleteRequest,
    UpdateRequest,
)
from flyteplugins.union.internal.common import list_pb2
from flyteplugins.union.internal.common.cluster_pb2 import (
    ClusterPoolConfig,
    ImageRegistry,
    ObjectStoreRef,
    SecretStore,
)
from flyteplugins.union.internal.common.identifier_pb2 import ClusterIdentifier, ClusterPoolIdentifier
from flyteplugins.union.remote._authorship import AuthorshipMixin
from flyteplugins.union.utils._cluster_pool import SECRET_STORE_PREFIX, SECRET_STORE_TYPES


def _secret_store_type_value(name: str) -> int:
    """Resolve a secret-store-type name (short or fully-qualified) to its enum value."""
    full = name if name.startswith(SECRET_STORE_PREFIX) else SECRET_STORE_PREFIX + name
    try:
        return SecretStore.SecretStoreType.Value(full.upper())
    except ValueError as e:
        raise ValueError(f"Invalid secret store type {name!r}. Valid types: {', '.join(SECRET_STORE_TYPES)}") from e


def _build_config(
    *,
    object_store_uri: str,
    object_store_endpoint: str = "",
    secret_store_type: str,
    secret_store_locator: str = "",
    image_registry: str = "",
) -> ClusterPoolConfig:
    cfg = ClusterPoolConfig(
        object_store_ref=ObjectStoreRef(uri=object_store_uri, endpoint=object_store_endpoint),
        secret_store=SecretStore(
            type=_secret_store_type_value(secret_store_type),
            locator=secret_store_locator,
        ),
    )
    if image_registry:
        cfg.image_registry.CopyFrom(ImageRegistry(locator=image_registry))
    return cfg


@dataclass
class ClusterPool(AuthorshipMixin, ToJSONMixin):
    """Represents a Union cluster pool — the configuration shared by its member clusters."""

    pb2: ClusterPoolPb2

    @property
    def name(self) -> str:
        return self.pb2.id.name

    @property
    def organization(self) -> str:
        return self.pb2.id.organization

    @property
    def member_clusters(self) -> list[str]:
        return [c.name for c in self.pb2.member_clusters]

    # -- Config (object store / secret store / image registry) -----------

    @property
    def object_store_uri(self) -> str:
        return self.pb2.config.object_store_ref.uri

    @property
    def object_store_endpoint(self) -> str:
        return self.pb2.config.object_store_ref.endpoint

    @property
    def secret_store_type(self) -> str:
        return SecretStore.SecretStoreType.Name(self.pb2.config.secret_store.type).removeprefix(SECRET_STORE_PREFIX)

    @property
    def secret_store_locator(self) -> str:
        return self.pb2.config.secret_store.locator

    @property
    def image_registry(self) -> str:
        return self.pb2.config.image_registry.locator

    # -- Soft-delete marker ----------------------------------------------

    @property
    def deleted_at(self) -> str:
        """When the pool was soft-deleted, or "" if it is live."""
        ts = self.pb2.deleted_at
        if not ts.seconds and not ts.nanos:
            return ""
        return ts.ToDatetime().isoformat()

    @property
    def is_deleted(self) -> bool:
        return self.pb2.HasField("deleted_at")

    def __rich_repr__(self):
        yield "name", self.name
        yield "clusters", ", ".join(self.member_clusters) or "—"
        yield "object store", self.object_store_uri or "—"
        yield "secret store", self.secret_store_type or "—"
        yield "image registry", self.image_registry or "—"
        if self.is_deleted:
            yield "deleted_at", self.deleted_at

    @syncify
    @classmethod
    async def create(
        cls,
        name: str,
        *,
        object_store_uri: str,
        secret_store_type: str,
        object_store_endpoint: str = "",
        secret_store_locator: str = "",
        image_registry: str = "",
        member_clusters: list[str] | None = None,
    ) -> None:
        """Create a cluster pool.

        Args:
            name: Pool name.
            object_store_uri: Object store URI (required), e.g. ``s3://my-bucket/prefix``.
            secret_store_type: Secret store type (required). One of :data:`SECRET_STORE_TYPES`.
            object_store_endpoint: Optional custom object store endpoint.
            secret_store_locator: Optional secret store path/identifier.
            image_registry: Optional image registry locator.
            member_clusters: Optional cluster names to include in the pool.
        """
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterPoolServiceClient(**client.session_config.connect_kwargs())

        pool = ClusterPoolPb2(
            id=ClusterPoolIdentifier(name=name, organization=org),
            member_clusters=[ClusterIdentifier(name=c, organization=org) for c in (member_clusters or [])],
            config=_build_config(
                object_store_uri=object_store_uri,
                object_store_endpoint=object_store_endpoint,
                secret_store_type=secret_store_type,
                secret_store_locator=secret_store_locator,
                image_registry=image_registry,
            ),
        )
        await svc.create(CreateRequest(cluster_pool=pool))

    @syncify
    @classmethod
    async def update(
        cls,
        name: str,
        *,
        object_store_uri: str,
        secret_store_type: str,
        object_store_endpoint: str = "",
        secret_store_locator: str = "",
        image_registry: str = "",
        member_clusters: list[str] | None = None,
    ) -> None:
        """Update a cluster pool's configuration."""
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterPoolServiceClient(**client.session_config.connect_kwargs())

        pool = ClusterPoolPb2(
            id=ClusterPoolIdentifier(name=name, organization=org),
            member_clusters=[ClusterIdentifier(name=c, organization=org) for c in (member_clusters or [])],
            config=_build_config(
                object_store_uri=object_store_uri,
                object_store_endpoint=object_store_endpoint,
                secret_store_type=secret_store_type,
                secret_store_locator=secret_store_locator,
                image_registry=image_registry,
            ),
        )
        await svc.update(UpdateRequest(cluster_pool=pool))

    @syncify
    @classmethod
    async def get(cls, name: str) -> ClusterPool:
        """Get a cluster pool by name."""
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterPoolServiceClient(**client.session_config.connect_kwargs())

        response = await svc.get(GetRequest(id=ClusterPoolIdentifier(name=name, organization=org)))
        return cls(pb2=response.cluster_pool)

    @syncify
    @classmethod
    async def listall(cls, *, limit: int = 100, deleted: bool = False) -> AsyncIterator[ClusterPool]:
        """List all cluster pools in the organization.

        With ``deleted=True`` the server returns *only* soft-deleted pools (it
        filters on the ``deleted_at`` marker, which live pools never carry) —
        that is how a deleted pool is discovered before ``ClusterPool.undelete``.
        """
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterPoolServiceClient(**client.session_config.connect_kwargs())

        # Live pools carry no deleted_at, so EXISTS selects exactly the deleted
        # ones; omitting the filter entirely is the server's live-only default.
        filters = [list_pb2.Filter(function=list_pb2.Filter.EXISTS, field="deleted_at")] if deleted else None

        token = None
        i = 0
        while True:
            request = ListRequest(
                organization=org,
                request=list_pb2.ListRequest(limit=min(100, limit), token=token, filters=filters),
            )
            response = await svc.list(request)
            token = response.token

            for pool in response.cluster_pools:
                i += 1
                if i > limit:
                    return
                yield cls(pb2=pool)

            if not token:
                break

    @syncify
    @classmethod
    async def delete(cls, name: str) -> None:
        """Soft-delete a cluster pool by name.

        The record is kept but marked deleted: the pool disappears from
        ``ClusterPool.get`` / ``ClusterPool.listall`` and can no longer be
        assigned to a cluster or a queue. It keeps its name reserved —
        ``ClusterPool.create`` with the same name is rejected until the pool is
        undeleted. Use ``ClusterPool.listall(deleted=True)`` to find deleted
        pools and ``ClusterPool.undelete`` to restore one.

        The pool must be empty: no member clusters and no live queues assigned to
        it, otherwise the server rejects the request. Queues that are themselves
        soft-deleted do not block the delete, but they can only be undeleted once
        the pool is. Deleting an already deleted pool is rejected. The reserved
        ``default`` pool follows the same rules: deleting it requires draining
        and deleting its ``default`` queue first, and while the pool is deleted,
        ``Cluster.create`` with no pool name is rejected instead of falling back
        to it.
        """
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterPoolServiceClient(**client.session_config.connect_kwargs())

        await svc.delete(DeleteRequest(id=ClusterPoolIdentifier(name=name, organization=org)))

    @syncify
    @classmethod
    async def undelete(cls, name: str) -> ClusterPool:
        """Restore a soft-deleted cluster pool.

        The pool comes back with the config it had when it was deleted. Queues
        and clusters that were soft-deleted while assigned to it stay deleted and
        can now be undeleted too. Undeleting a pool that is not deleted is
        rejected by the server.
        """
        ensure_client()
        client = get_client()
        org = get_init_config().org
        svc = ClusterPoolServiceClient(**client.session_config.connect_kwargs())

        response = await svc.undelete(UndeleteRequest(id=ClusterPoolIdentifier(name=name, organization=org)))
        return cls(pb2=response.cluster_pool)
