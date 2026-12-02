from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_document_kind import MarketplaceDocumentKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminVerificationDocumentRequest")


@_attrs_define
class AdminVerificationDocumentRequest:
    """
    Attributes:
        kind (MarketplaceDocumentKind): What a stored object is evidence of. `photo_id` covers passport, national
            identity card, driving licence and residence permit — there is no country list, and a student, workplace or
            library card is not government-issued and is not accepted.
        reason (str): What is wrong and what to send. Shown to the seller.
        due_on (datetime.date | Unset):
        holds_payouts (bool | Unset): Stop payouts until the request is satisfied. Set explicitly, because defaulting it
            true makes every routine "send a clearer scan" a payment stoppage. Default: False.
    """

    kind: MarketplaceDocumentKind
    reason: str
    due_on: datetime.date | Unset = UNSET
    holds_payouts: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        reason = self.reason

        due_on: str | Unset = UNSET
        if not isinstance(self.due_on, Unset):
            due_on = self.due_on.isoformat()

        holds_payouts = self.holds_payouts

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "reason": reason,
            }
        )
        if due_on is not UNSET:
            field_dict["due_on"] = due_on
        if holds_payouts is not UNSET:
            field_dict["holds_payouts"] = holds_payouts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = MarketplaceDocumentKind(d.pop("kind"))

        reason = d.pop("reason")

        _due_on = d.pop("due_on", UNSET)
        due_on: datetime.date | Unset
        if isinstance(_due_on, Unset):
            due_on = UNSET
        else:
            due_on = datetime.date.fromisoformat(_due_on)

        holds_payouts = d.pop("holds_payouts", UNSET)

        admin_verification_document_request = cls(
            kind=kind,
            reason=reason,
            due_on=due_on,
            holds_payouts=holds_payouts,
        )

        admin_verification_document_request.additional_properties = d
        return admin_verification_document_request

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
