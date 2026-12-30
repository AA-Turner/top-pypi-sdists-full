"""Organizations: the tenant that a workspace belongs to."""

from __future__ import annotations

# Python internals
from collections.abc import AsyncIterable, Awaitable, Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any, Generic, overload

# Current package
from dlthub_sdk._glue.base import Collection, Entity
from dlthub_sdk._glue.context import Async, Listing, M, Sync, _Ctx
from dlthub_sdk._glue.enums import EntityKind
from dlthub_sdk.domain.workspaces import Workspace, Workspaces

if TYPE_CHECKING:
    # Typing only: domain never imports _gen at runtime.
    # Current package
    from dlthub_sdk._gen.api.models import OrganizationMeResponse, OrganizationResponse


@dataclass(frozen=True)
class Membership(Generic[M]):
    """A workspace that the caller belongs to, with the role of the caller."""

    # doc: sdk
    workspace: Workspace[M]
    """The workspace, bound and ready to navigate from."""
    role: str
    """The role of the user in the workspace."""


@dataclass(frozen=True)
class OrganizationCaller(Generic[M]):
    """Who the token belongs to, and what the caller can do in one organization."""

    email: str
    """The email of the current user."""
    user_id: str
    """The ID of the current user."""
    organization_membership_id: str
    """The ID of the organization member for this organization."""
    role: str
    """The role of the user in this organization."""
    workspace_memberships: tuple[Membership[M], ...]
    """The workspaces of the organization that the caller belongs to."""

    @staticmethod
    def _from_payload(
        ctx: _Ctx[Any], payload: OrganizationMeResponse
    ) -> OrganizationCaller[Any]:
        return OrganizationCaller(
            email=payload.email,
            user_id=str(payload.user_id),
            organization_membership_id=str(payload.organization_membership_id),
            role=payload.role,
            workspace_memberships=tuple(
                Membership(
                    workspace=Workspace._from_payload(ctx, m.workspace), role=m.role
                )
                for m in (
                    payload.workspace_memberships
                    if isinstance(payload.workspace_memberships, list)
                    else ()
                )
            ),
        )


@dataclass(frozen=True, repr=False)
class Organization(Entity[M]):
    """An organization: the tenant that owns workspaces, members and billing."""

    id: str
    """Unique ID (a UUID)."""
    name: str
    """The name of the organization."""
    description: str | None
    """Free-text description of the organization; `None` when none is set."""
    dataplane_id: str | None
    """Data plane of the organization's workspaces; `None` until a region is set."""
    dataplane_url: str | None
    """Base URL of the organization's data plane, `https://<dataplane_id>.dlthub.com`,
    where the Dataplane, Logs and Telemetry APIs are served; `None` until a region is
    set.
    """
    created_at: datetime
    """When it was created."""

    _identity = ("id", "name")
    _kind = EntityKind.ORGANIZATION

    @overload
    def set_dataplane(
        self: Organization[Sync], *, dataplane_id: str
    ) -> Organization[Sync]: ...

    @overload
    def set_dataplane(
        self: Organization[Async], *, dataplane_id: str
    ) -> Awaitable[Organization[Async]]: ...

    def set_dataplane(
        self, *, dataplane_id: str
    ) -> Organization[Any] | Awaitable[Organization[Any]]:
        """Set the data plane that holds the workspaces of this organization.

        The organization needs a data plane before it can hold a workspace. The
        data plane fixes where the data of the workspaces resides. The choice is
        final.

        Args:
            dataplane_id: The data plane to assign.

        Returns:
            A fresh snapshot. Async mode returns an awaitable.

        Raises:
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            Conflict: The organization already has a data plane.
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            NotFound: The organization does not exist.
        """
        organization_id = self.id
        return self._ctx.run(
            lambda t: t.set_region_organization(
                organization_id=organization_id, dataplane_id=dataplane_id
            ),
            Organization._from_payload,
        )

    @overload
    def me(self: Organization[Sync]) -> OrganizationCaller[Sync]: ...

    @overload
    def me(self: Organization[Async]) -> Awaitable[OrganizationCaller[Async]]: ...

    def me(self) -> OrganizationCaller[Any] | Awaitable[OrganizationCaller[Any]]:
        """Return who the caller is in this organization, with role and workspaces.

        It works for an API key and for a user token.

        Returns:
            The identity, role and workspace memberships of the caller in this
            organization. Async mode returns an awaitable.

        Raises:
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            NotFound: The organization no longer exists.
        """
        organization_id = self.id
        return self._ctx.run(
            lambda t: t.get_organization_me(organization_id=organization_id),
            OrganizationCaller._from_payload,
        )

    @property
    def workspaces(self) -> Workspaces[M]:
        """The workspaces in this organization.

        Returns:
            A collection scoped to this organization, so ``list()`` needs no
            ``organization_id``.
        """
        return Workspaces(self._ctx)

    @staticmethod
    def _from_payload(
        ctx: _Ctx[Any], payload: OrganizationResponse
    ) -> Organization[Any]:
        organization_id = str(payload.id)
        return Organization._bind(
            ctx.narrow(organization_id=organization_id),
            Organization(
                id=organization_id,
                name=payload.name,
                description=payload.description,
                dataplane_id=payload.dataplane_id,
                dataplane_url=payload.dataplane_url,
                created_at=payload.created_at,
            ),
        )


class Organizations(Collection[M]):
    """The organizations the caller belongs to."""

    _entity = Organization

    def _listing(self) -> Listing[OrganizationResponse]:
        return lambda t, limit, offset: t.list_organizations(limit=limit, offset=offset)

    @overload
    def get(self: Organizations[Sync], *, id: str) -> Organization[Sync]: ...

    @overload
    def get(
        self: Organizations[Async], *, id: str
    ) -> Awaitable[Organization[Async]]: ...

    def get(self, *, id: str) -> Organization[Any] | Awaitable[Organization[Any]]:
        """Return one organization by ID.

        Args:
            id: The organization UUID.

        Returns:
            The organization. Async mode returns an awaitable.

        Raises:
            BadRequest: The runtime rejected the request as invalid. `message`, `code`
                and `fields` say why.
            NotAuthorized: The caller lacks the access that this call needs. `message`
                says why.
            NotFound: The organization does not exist.
        """
        return self._ctx.run(
            lambda t: t.get_organization(organization_id=id),
            Organization._from_payload,
        )

    @overload
    def count(self: Organizations[Sync]) -> int: ...

    @overload
    def count(self: Organizations[Async]) -> Awaitable[int]: ...

    def count(self) -> int | Awaitable[int]:
        """Return how many organizations the caller belongs to.

        Returns:
            The organization count, which saturates at 10,001. Async mode returns
            an awaitable.
        """
        return self._ctx.count(self._listing())

    @overload
    def list(
        self: Organizations[Sync], *, limit: int | None = None, offset: int = 0
    ) -> Iterable[Organization[Sync]]: ...

    @overload
    def list(
        self: Organizations[Async], *, limit: int | None = None, offset: int = 0
    ) -> AsyncIterable[Organization[Async]]: ...

    def list(
        self, *, limit: int | None = None, offset: int = 0
    ) -> Iterable[Organization[Any]] | AsyncIterable[Organization[Any]]:
        """Yield the organizations that the caller belongs to, page by page.

        It needs no scope, so it is the entry point when the caller knows no IDs
        yet.

        Args:
            limit: The most items to return. ``None`` returns every item up to
                item 10,100, where the runtime stops paging.
            offset: The number of items that the runtime skips first.

        Returns:
            An iterable of organizations. Async mode returns an async iterable.

        Raises:
            ValueError: A negative ``limit`` or ``offset``.
        """
        return self._ctx.page(
            self._listing(), Organization._from_payload, limit=limit, offset=offset
        )
