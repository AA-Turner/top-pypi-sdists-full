from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_document_kind import MarketplaceDocumentKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminVerificationDocumentRequestRow")


@_attrs_define
class AdminVerificationDocumentRequestRow:
    """
    Attributes:
        id (UUID):
        kind (MarketplaceDocumentKind): What a stored object is evidence of. `photo_id` covers passport, national
            identity card, driving licence and residence permit — there is no country list, and a student, workplace or
            library card is not government-issued and is not accepted.
        reason (str):
        open_ (bool):
        requested_at (datetime.datetime):
        due_on (datetime.date | None | Unset):
        holds_payouts (bool | Unset):
        requested_by (str | Unset):
        satisfied_at (datetime.datetime | None | Unset):
    """

    id: UUID
    kind: MarketplaceDocumentKind
    reason: str
    open_: bool
    requested_at: datetime.datetime
    due_on: datetime.date | None | Unset = UNSET
    holds_payouts: bool | Unset = UNSET
    requested_by: str | Unset = UNSET
    satisfied_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        reason = self.reason

        open_ = self.open_

        requested_at = self.requested_at.isoformat()

        due_on: None | str | Unset
        if isinstance(self.due_on, Unset):
            due_on = UNSET
        elif isinstance(self.due_on, datetime.date):
            due_on = self.due_on.isoformat()
        else:
            due_on = self.due_on

        holds_payouts = self.holds_payouts

        requested_by = self.requested_by

        satisfied_at: None | str | Unset
        if isinstance(self.satisfied_at, Unset):
            satisfied_at = UNSET
        elif isinstance(self.satisfied_at, datetime.datetime):
            satisfied_at = self.satisfied_at.isoformat()
        else:
            satisfied_at = self.satisfied_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "reason": reason,
                "open": open_,
                "requested_at": requested_at,
            }
        )
        if due_on is not UNSET:
            field_dict["due_on"] = due_on
        if holds_payouts is not UNSET:
            field_dict["holds_payouts"] = holds_payouts
        if requested_by is not UNSET:
            field_dict["requested_by"] = requested_by
        if satisfied_at is not UNSET:
            field_dict["satisfied_at"] = satisfied_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = MarketplaceDocumentKind(d.pop("kind"))

        reason = d.pop("reason")

        open_ = d.pop("open")

        requested_at = datetime.datetime.fromisoformat(d.pop("requested_at"))

        def _parse_due_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                due_on_type_0 = datetime.date.fromisoformat(data)

                return due_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        due_on = _parse_due_on(d.pop("due_on", UNSET))

        holds_payouts = d.pop("holds_payouts", UNSET)

        requested_by = d.pop("requested_by", UNSET)

        def _parse_satisfied_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                satisfied_at_type_0 = datetime.datetime.fromisoformat(data)

                return satisfied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        satisfied_at = _parse_satisfied_at(d.pop("satisfied_at", UNSET))

        admin_verification_document_request_row = cls(
            id=id,
            kind=kind,
            reason=reason,
            open_=open_,
            requested_at=requested_at,
            due_on=due_on,
            holds_payouts=holds_payouts,
            requested_by=requested_by,
            satisfied_at=satisfied_at,
        )

        admin_verification_document_request_row.additional_properties = d
        return admin_verification_document_request_row

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
