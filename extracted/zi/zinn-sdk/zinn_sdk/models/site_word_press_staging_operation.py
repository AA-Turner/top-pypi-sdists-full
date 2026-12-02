from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_word_press_staging_operation_kind import SiteWordPressStagingOperationKind
from ..models.site_word_press_staging_operation_mode import SiteWordPressStagingOperationMode
from ..models.site_word_press_staging_operation_status import SiteWordPressStagingOperationStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteWordPressStagingOperation")


@_attrs_define
class SiteWordPressStagingOperation:
    """One staging operation running, or recently finished, on the platform's own queue.

    ⛔ The work happens outside the request (see `operations` on `SiteWordPressStaging`), so this row — not the HTTP
    status — is what says whether a customer's staging copy was actually made, published, deleted or reinstalled.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            kind (SiteWordPressStagingOperationKind): Which staging operation this row is.
            mode (SiteWordPressStagingOperationMode): The publish scope, for `kind: publish` only — empty for every other
                kind. It is the scope the engine **resolved and validated**, so a client can show the customer exactly what is
                being copied rather than what was typed.
            status (SiteWordPressStagingOperationStatus): `queued` is what a `202` returns. `succeeded` and `failed` are
                both terminal and both are written, so *"still running"* is never inferred from the absence of a result.
            message (str): Customer-facing English, and only meaningful when `status` is `failed`. It never carries a vendor
                sentence or a stack trace.
            created_at (datetime.datetime):
            started_at (datetime.datetime | None | Unset): When the platform picked the operation up. Null while `queued`.
            finished_at (datetime.datetime | None | Unset): When it settled. Null until terminal.
    """

    id: UUID
    kind: SiteWordPressStagingOperationKind
    mode: SiteWordPressStagingOperationMode
    status: SiteWordPressStagingOperationStatus
    message: str
    created_at: datetime.datetime
    started_at: datetime.datetime | None | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        mode = self.mode.value

        status = self.status.value

        message = self.message

        created_at = self.created_at.isoformat()

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "mode": mode,
                "status": status,
                "message": message,
                "created_at": created_at,
            }
        )
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = SiteWordPressStagingOperationKind(d.pop("kind"))

        mode = SiteWordPressStagingOperationMode(d.pop("mode"))

        status = SiteWordPressStagingOperationStatus(d.pop("status"))

        message = d.pop("message")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        started_at = _parse_started_at(d.pop("started_at", UNSET))

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        site_word_press_staging_operation = cls(
            id=id,
            kind=kind,
            mode=mode,
            status=status,
            message=message,
            created_at=created_at,
            started_at=started_at,
            finished_at=finished_at,
        )

        return site_word_press_staging_operation
