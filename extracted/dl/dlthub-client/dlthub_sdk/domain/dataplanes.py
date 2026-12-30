"""Data planes: they hold the data of a workspace and run its jobs."""

from __future__ import annotations

# Python internals
from collections.abc import Awaitable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, overload

# Current package
from dlthub_sdk._glue.base import Entity, Namespace
from dlthub_sdk._glue.context import Async, M, Sync, _Ctx
from dlthub_sdk._glue.enums import EntityKind

if TYPE_CHECKING:
    # Typing only: domain never imports _gen at runtime.
    # Current package
    from dlthub_sdk._gen.api.models import DataplaneResponse


@dataclass(frozen=True, repr=False)
class Dataplane(Entity[M]):
    """A data plane that an organization can use for its workspaces."""

    id: str
    """Data plane id, e.g. `eu1`; also the subdomain of its URL."""
    name: str
    """Human-readable data plane name."""
    region: str
    """Cloud region the data plane runs in, e.g. `europe-west4`."""
    description: str | None
    """Optional note about the data plane; `None` when there is none."""

    _identity = ("id", "region")
    _kind = EntityKind.DATAPLANE

    @staticmethod
    def _from_payload(ctx: _Ctx[Any], payload: DataplaneResponse) -> Dataplane[Any]:
        return Dataplane._bind(
            ctx,
            Dataplane(
                id=payload.id,
                name=payload.name,
                region=payload.region,
                description=(
                    payload.description
                    if isinstance(payload.description, str)
                    else None
                ),
            ),
        )

    @staticmethod
    def _all_from_payload(
        ctx: _Ctx[Any], payload: list[DataplaneResponse]
    ) -> tuple[Dataplane[Any], ...]:
        return tuple(Dataplane._from_payload(ctx, item) for item in payload)


class Dataplanes(Namespace[M]):
    """The data planes that this caller can choose from.

    The runtime returns them in one response, so there is nothing to page and no
    count.
    """

    @overload
    def list(self: Dataplanes[Sync]) -> tuple[Dataplane[Sync], ...]: ...

    @overload
    def list(
        self: Dataplanes[Async],
    ) -> Awaitable[tuple[Dataplane[Async], ...]]: ...

    def list(
        self,
    ) -> tuple[Dataplane[Any], ...] | Awaitable[tuple[Dataplane[Any], ...]]:
        """Return every data plane available to this caller.

        It needs no organization or workspace, like :meth:`Organizations.list`.

        Returns:
            All of them, in the order of the runtime. Async mode returns an
            awaitable.
        """
        return self._ctx.run(lambda t: t.list_dataplanes(), Dataplane._all_from_payload)
