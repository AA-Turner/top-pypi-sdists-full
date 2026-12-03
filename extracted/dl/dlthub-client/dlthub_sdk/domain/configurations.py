"""Configurations: the versioned settings files of a workspace."""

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
        ConfigurationResponse,
        ListPageConfigurationResponse,
    )
    from dlthub_sdk._gen.dataplane_api.models import (
        ConfigurationResponse as DataplaneConfigurationResponse,
    )

    #: The upload answers with the data plane's own copy of the class.
    ConfigurationPayload = ConfigurationResponse | DataplaneConfigurationResponse


@dataclass(frozen=True, repr=False)
class Configuration(Entity[M]):
    """One uploaded version of the configuration of a workspace."""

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
    profiles: tuple[str, ...]
    """Profile names found in `<profile>.config.toml` / `<profile>.secrets.toml` file
    names, sorted.
    """
    created_at: datetime
    """When it was created."""
    created_by: str
    """The `organization_membership_id` of the member who uploaded it."""
    updated_at: datetime
    """When it was last changed."""

    _identity = ("version", "id")
    _kind = EntityKind.CONFIGURATION

    @overload
    def files(self: Configuration[Sync]) -> tuple[FileEntry, ...]: ...

    @overload
    def files(self: Configuration[Async]) -> Awaitable[tuple[FileEntry, ...]]: ...

    def files(self) -> tuple[FileEntry, ...] | Awaitable[tuple[FileEntry, ...]]:
        """List the files that this configuration holds.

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
            NotFound: The configuration no longer exists.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()
        dataplane_url = self._ctx.require_dataplane()
        configuration_id = self.id
        return self._ctx.run(
            lambda t: t.get_configuration_files(
                workspace_id=workspace_id,
                dataplane_url=dataplane_url,
                configuration_id=configuration_id,
            ),
            FileEntry._all_from_payload,
        )

    @staticmethod
    def _from_payload(
        ctx: _Ctx[Any], payload: ConfigurationPayload
    ) -> Configuration[Any]:
        return Configuration._bind(
            ctx,
            Configuration(
                version=payload.version,
                id=str(payload.id),
                content_hash=payload.content_hash,
                file_count=payload.file_count,
                size_bytes=payload.size_bytes,
                profiles=tuple(payload.profiles),
                created_at=payload.created_at,
                created_by=str(payload.created_by),
                updated_at=payload.updated_at,
            ),
        )


class Configurations(Collection[M]):
    """The configurations of one workspace.

    :meth:`list` yields the newest version first.
    """

    _entity = Configuration

    def _listing(self) -> Listing[ConfigurationResponse]:
        workspace_id = self._ctx.require_workspace()
        return lambda t, limit, offset: t.list_configurations(
            workspace_id=workspace_id, limit=limit, offset=offset, version=None
        )

    @overload
    def upload(
        self: Configurations[Sync], *, data: bytes | BinaryIO
    ) -> Configuration[Sync]: ...

    @overload
    def upload(
        self: Configurations[Async], *, data: bytes | BinaryIO
    ) -> Awaitable[Configuration[Async]]: ...

    def upload(
        self, *, data: bytes | BinaryIO
    ) -> Configuration[Any] | Awaitable[Configuration[Any]]:
        """Store a new version of the configuration of the workspace.

        The runtime reads the hash, the file list and the profile names from the
        package. An unchanged upload has the same hash as
        ``latest().content_hash``, so a caller can skip it.

        Args:
            data: A configuration package built by dlt's package builder (a
                gzipped tar of the ``.dlt`` folder that carries dlt's
                ``manifest.yaml``), as bytes or a binary file object.

        Returns:
            The stored configuration, one version after the latest. Async mode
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
            lambda t: t.upload_configuration(workspace_id=workspace_id, data=data),
            Configuration._from_payload,
        )

    @overload
    def get(self: Configurations[Sync], *, version: int) -> Configuration[Sync]: ...

    @overload
    def get(
        self: Configurations[Async], *, version: int
    ) -> Awaitable[Configuration[Async]]: ...

    def get(
        self, *, version: int
    ) -> Configuration[Any] | Awaitable[Configuration[Any]]:
        """Return one configuration by version.

        Args:
            version: The version to read, counting up from 1.

        Returns:
            The configuration. Async mode returns an awaitable.

        Raises:
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            NotFound: The workspace has no such version.
            ScopeMissing: No workspace in scope.
        """
        workspace_id = self._ctx.require_workspace()

        def parse(
            ctx: _Ctx[Any], payload: ListPageConfigurationResponse
        ) -> Configuration[Any]:
            if not payload.items:
                raise NotFound(EntityKind.CONFIGURATION, str(version))
            return Configuration._from_payload(ctx, payload.items[0])

        return self._ctx.run(
            lambda t: t.list_configurations(
                workspace_id=workspace_id, limit=1, offset=0, version=version
            ),
            parse,
        )

    @overload
    def latest(self: Configurations[Sync]) -> Configuration[Sync]: ...

    @overload
    def latest(self: Configurations[Async]) -> Awaitable[Configuration[Async]]: ...

    def latest(self) -> Configuration[Any] | Awaitable[Configuration[Any]]:
        """Return the configuration that a new job run uses.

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
            lambda t: t.get_configuration_latest(workspace_id=workspace_id),
            Configuration._from_payload,
        )

    @overload
    def count(self: Configurations[Sync]) -> int: ...

    @overload
    def count(self: Configurations[Async]) -> Awaitable[int]: ...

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
        self: Configurations[Sync], *, limit: int | None = None, offset: int = 0
    ) -> Iterable[Configuration[Sync]]: ...

    @overload
    def list(
        self: Configurations[Async], *, limit: int | None = None, offset: int = 0
    ) -> AsyncIterable[Configuration[Async]]: ...

    def list(
        self, *, limit: int | None = None, offset: int = 0
    ) -> Iterable[Configuration[Any]] | AsyncIterable[Configuration[Any]]:
        """Yield the configurations of the workspace, page by page.

        Args:
            limit: The most items to return. ``None`` returns every item up to
                item 10,100, where the runtime stops paging.
            offset: The number of items that the runtime skips first.

        Returns:
            An iterable of configurations. Async mode returns an async iterable.

        Raises:
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            ScopeMissing: No workspace in scope.
            ValueError: A negative ``limit`` or ``offset``.
        """
        return self._ctx.page(
            self._listing(), Configuration._from_payload, limit=limit, offset=offset
        )
