"""Deployments: the versioned code that a workspace runs."""

from __future__ import annotations

# Python internals
from dataclasses import dataclass
from datetime import datetime
from typing import (
    TYPE_CHECKING,
    Any,
    AsyncIterable,
    Awaitable,
    BinaryIO,
    Iterable,
    overload,
)

# Current package
from dlthub_sdk._glue.base import Collection, Entity
from dlthub_sdk._glue.context import Async, Listing, M, Sync, _Ctx
from dlthub_sdk._glue.enums import EntityKind
from dlthub_sdk.domain.files import FileEntry
from dlthub_sdk.errors import NotFound

if TYPE_CHECKING:
    # Typing only: domain never imports _gen at runtime.
    # Current package
    from dlthub_sdk._gen.api.models import (
        DeploymentResponse,
        ListPageDeploymentResponse,
    )
    from dlthub_sdk._gen.dataplane_api.models import (
        DeploymentResponse as DataplaneDeploymentResponse,
    )

    #: The upload answers with the data plane's own copy of the class.
    DeploymentPayload = DeploymentResponse | DataplaneDeploymentResponse


@dataclass(frozen=True, repr=False)
class Deployment(Entity[M]):
    """One uploaded version of the code of a workspace."""

    version: int
    """Version number within the workspace, starting at 1 and incremented by each
    upload.
    """
    id: str
    """Unique ID (a UUID)."""
    content_hash: str
    """Hash of the package contents: base64 SHA3-256 over each file's path and digest,
    as dlt computes when building the package; identical file sets give identical
    hashes.
    """
    file_count: int
    """Number of files in the package."""
    size_bytes: int
    """Size of the uploaded package in bytes."""
    requirements_size_bytes: int
    """Size of the uploaded requirements file in bytes."""
    created_at: datetime
    """When it was created."""
    created_by: str
    """The `organization_membership_id` of the member who uploaded it."""
    updated_at: datetime
    """When it was last changed."""

    _identity = ("version", "id")
    _kind = EntityKind.DEPLOYMENT

    @overload
    def files(self: Deployment[Sync]) -> tuple[FileEntry, ...]: ...

    @overload
    def files(self: Deployment[Async]) -> Awaitable[tuple[FileEntry, ...]]: ...

    def files(self) -> tuple[FileEntry, ...] | Awaitable[tuple[FileEntry, ...]]:
        """List the files that this deployment holds.

        The runtime stores the file list with the content, not with the record. So
        every call reads it again.

        Returns:
            One entry per file, in the order of the runtime. Async mode returns an
            awaitable.

        Raises:
            DataplaneTokenRejected: The data plane rejected the token that the
                runtime issued for it.
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            NotFound: The deployment no longer exists.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        dataplane_url = self._ctx.require_dataplane()
        deployment_id = self.id
        return self._ctx.run(
            lambda t: t.get_deployment_files(
                workspace_id=workspace_id,
                dataplane_url=dataplane_url,
                deployment_id=deployment_id,
            ),
            FileEntry._all_from_payload,
        )

    @staticmethod
    def _from_payload(ctx: _Ctx[Any], payload: DeploymentPayload) -> Deployment[Any]:
        return Deployment._bind(
            ctx,
            Deployment(
                version=payload.version,
                id=str(payload.id),
                content_hash=payload.content_hash,
                file_count=payload.file_count,
                size_bytes=payload.size_bytes,
                requirements_size_bytes=payload.requirements_size_bytes,
                created_at=payload.created_at,
                created_by=str(payload.created_by),
                updated_at=payload.updated_at,
            ),
        )


class Deployments(Collection[M]):
    """The deployments of one workspace.

    :meth:`list` yields the newest version first.
    """

    _entity = Deployment

    def _listing(self) -> Listing[DeploymentResponse]:
        workspace_id = self._ctx.require_workspace()
        return lambda t, limit, offset: t.list_deployments(
            workspace_id=workspace_id, limit=limit, offset=offset, version=None
        )

    @overload
    def upload(
        self: Deployments[Sync],
        *,
        code: bytes | BinaryIO,
        requirements: bytes | BinaryIO,
    ) -> Deployment[Sync]: ...

    @overload
    def upload(
        self: Deployments[Async],
        *,
        code: bytes | BinaryIO,
        requirements: bytes | BinaryIO,
    ) -> Awaitable[Deployment[Async]]: ...

    def upload(
        self, *, code: bytes | BinaryIO, requirements: bytes | BinaryIO
    ) -> Deployment[Any] | Awaitable[Deployment[Any]]:
        """Store a new version of the code of the workspace.

        The runtime derives the hash, the size and the file list from the package.
        An unchanged upload has the same hash as ``latest().content_hash``, so a
        caller can skip it.

        Args:
            code: A deployment package built by dlt's package builder (a
                gzipped tar that carries dlt's ``manifest.yaml``), as bytes or a
                binary file object.
            requirements: The requirements that go with it, as bytes or a binary
                file object. Opaque to the SDK.

        Returns:
            The stored deployment, one version after the latest. Async mode
            returns an awaitable.

        Raises:
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            Conflict: The current state does not allow the call, for example an
                archived workspace. `code` and `message` say why.
            DataplaneTokenRejected: The data plane rejected the token that the
                runtime issued for it.
            InvalidResponse: The runtime returned an upload address that this SDK
                version cannot use. A newer ``dlthub-client`` can use it.
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            ScopeMissing: No workspace in scope.
            TransportError: The upload did not complete. The runtime writes a
                version only after the content arrives. Without a response, the
                SDK cannot tell if it arrived. ``latest()`` shows if the version
                exists.
        """
        workspace_id = self._ctx.require_workspace()
        return self._ctx.run(
            lambda t: t.upload_deployment(
                workspace_id=workspace_id, code=code, requirements=requirements
            ),
            Deployment._from_payload,
        )

    @overload
    def get(self: Deployments[Sync], *, version: int) -> Deployment[Sync]: ...

    @overload
    def get(
        self: Deployments[Async], *, version: int
    ) -> Awaitable[Deployment[Async]]: ...

    def get(self, *, version: int) -> Deployment[Any] | Awaitable[Deployment[Any]]:
        """Return one deployment by version.

        Args:
            version: The version to read, counting up from 1.

        Returns:
            The deployment. Async mode returns an awaitable.

        Raises:
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            NotFound: The workspace has no such version.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()

        def parse(
            ctx: _Ctx[Any], payload: ListPageDeploymentResponse
        ) -> Deployment[Any]:
            if not payload.items:
                raise NotFound(EntityKind.DEPLOYMENT, str(version))
            return Deployment._from_payload(ctx, payload.items[0])

        return self._ctx.run(
            lambda t: t.list_deployments(
                workspace_id=workspace_id, limit=1, offset=0, version=version
            ),
            parse,
        )

    @overload
    def latest(self: Deployments[Sync]) -> Deployment[Sync]: ...

    @overload
    def latest(self: Deployments[Async]) -> Awaitable[Deployment[Async]]: ...

    def latest(self) -> Deployment[Any] | Awaitable[Deployment[Any]]:
        """Return the deployment that a new job run uses.

        Returns:
            The newest version. Async mode returns an awaitable.

        Raises:
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            NotFound: The workspace has none yet.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        return self._ctx.run(
            lambda t: t.get_deployment_latest(workspace_id=workspace_id),
            Deployment._from_payload,
        )

    @overload
    def count(self: Deployments[Sync]) -> int: ...

    @overload
    def count(self: Deployments[Async]) -> Awaitable[int]: ...

    def count(self) -> int | Awaitable[int]:
        """Return how many versions the workspace holds.

        Returns:
            The count, which saturates at 10,001. Async mode returns an awaitable.

        Raises:
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            ScopeMissing: No workspace in scope.
        """
        return self._ctx.count(self._listing())

    @overload
    def list(
        self: Deployments[Sync], *, limit: int | None = None, offset: int = 0
    ) -> Iterable[Deployment[Sync]]: ...

    @overload
    def list(
        self: Deployments[Async], *, limit: int | None = None, offset: int = 0
    ) -> AsyncIterable[Deployment[Async]]: ...

    def list(
        self, *, limit: int | None = None, offset: int = 0
    ) -> Iterable[Deployment[Any]] | AsyncIterable[Deployment[Any]]:
        """Yield the deployments of the workspace, page by page.

        Args:
            limit: The most items to return. ``None`` returns every item up to
                item 10,100, where the runtime stops paging.
            offset: The number of items that the runtime skips first.

        Returns:
            An iterable of deployments. Async mode returns an async iterable.

        Raises:
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            ScopeMissing: No workspace in scope.
            ValueError: A negative ``limit`` or ``offset``.
        """
        return self._ctx.page(
            self._listing(), Deployment._from_payload, limit=limit, offset=offset
        )
