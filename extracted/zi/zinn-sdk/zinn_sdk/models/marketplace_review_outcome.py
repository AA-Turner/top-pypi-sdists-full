from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceReviewOutcome")


@_attrs_define
class MarketplaceReviewOutcome:
    """
    Attributes:
        listing_id (UUID):
        state (str):
        decision (str):
        decided_at (datetime.datetime | None | Unset):
        vendor_state (str | Unset): Reported because `reject_and_suspend` moves the vendor too. Without it a moderator
            has to go and look, and the two-in-one action buys nothing.
    """

    listing_id: UUID
    state: str
    decision: str
    decided_at: datetime.datetime | None | Unset = UNSET
    vendor_state: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        listing_id = str(self.listing_id)

        state = self.state

        decision = self.decision

        decided_at: None | str | Unset
        if isinstance(self.decided_at, Unset):
            decided_at = UNSET
        elif isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        vendor_state = self.vendor_state

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "listing_id": listing_id,
                "state": state,
                "decision": decision,
            }
        )
        if decided_at is not UNSET:
            field_dict["decided_at"] = decided_at
        if vendor_state is not UNSET:
            field_dict["vendor_state"] = vendor_state

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        listing_id = UUID(d.pop("listing_id"))

        state = d.pop("state")

        decision = d.pop("decision")

        def _parse_decided_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        decided_at = _parse_decided_at(d.pop("decided_at", UNSET))

        vendor_state = d.pop("vendor_state", UNSET)

        marketplace_review_outcome = cls(
            listing_id=listing_id,
            state=state,
            decision=decision,
            decided_at=decided_at,
            vendor_state=vendor_state,
        )

        marketplace_review_outcome.additional_properties = d
        return marketplace_review_outcome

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
