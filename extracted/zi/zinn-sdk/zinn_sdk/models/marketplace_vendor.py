from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.vendor_state import VendorState
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceVendor")


@_attrs_define
class MarketplaceVendor:
    """An org that additionally sells on the marketplace (docs/78 §3.1).

    Attributes:
        id (UUID):
        org_id (UUID): The organization that sells. Unique — one vendor profile per org.
        display_name (str):
        contact_email (str):
        country (str): ISO-3166-1 alpha-2, or empty until the vendor submits details.
        state (VendorState): docs/78 §3.2. `under_review` is the anti-fraud gate, not a formality; `suspended` hides
            live listings while existing orders finish; a `closed` vendor's outstanding balance still pays out.
        is_first_party (bool): Zinn® itself. Exactly one row carries it. Its listings skip approval, its sales take no
            commission and create no payout ledger entry (docs/78 §6).
        created_at (datetime.datetime):
        auto_publish (bool | Unset): s1006 (owner D56). When on (the default), a listing goes live by itself if the
            seller is KYC-verified and the content-policy scan finds nothing; staff are e-mailed the link and can take it
            down. Both the seller's and the listing type's switch must be on.
        guarantee_strikes (int | Unset): [A291] Credited link guarantees in the last 12 months (docs/78 §9c).
        guarantee_review_waiting (bool | Unset): [A291] A third-or-later strike is waiting for a take-down decision.
    """

    id: UUID
    org_id: UUID
    display_name: str
    contact_email: str
    country: str
    state: VendorState
    is_first_party: bool
    created_at: datetime.datetime
    auto_publish: bool | Unset = UNSET
    guarantee_strikes: int | Unset = UNSET
    guarantee_review_waiting: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        display_name = self.display_name

        contact_email = self.contact_email

        country = self.country

        state = self.state.value

        is_first_party = self.is_first_party

        created_at = self.created_at.isoformat()

        auto_publish = self.auto_publish

        guarantee_strikes = self.guarantee_strikes

        guarantee_review_waiting = self.guarantee_review_waiting

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "display_name": display_name,
                "contact_email": contact_email,
                "country": country,
                "state": state,
                "is_first_party": is_first_party,
                "created_at": created_at,
            }
        )
        if auto_publish is not UNSET:
            field_dict["auto_publish"] = auto_publish
        if guarantee_strikes is not UNSET:
            field_dict["guarantee_strikes"] = guarantee_strikes
        if guarantee_review_waiting is not UNSET:
            field_dict["guarantee_review_waiting"] = guarantee_review_waiting

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        display_name = d.pop("display_name")

        contact_email = d.pop("contact_email")

        country = d.pop("country")

        state = VendorState(d.pop("state"))

        is_first_party = d.pop("is_first_party")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        auto_publish = d.pop("auto_publish", UNSET)

        guarantee_strikes = d.pop("guarantee_strikes", UNSET)

        guarantee_review_waiting = d.pop("guarantee_review_waiting", UNSET)

        marketplace_vendor = cls(
            id=id,
            org_id=org_id,
            display_name=display_name,
            contact_email=contact_email,
            country=country,
            state=state,
            is_first_party=is_first_party,
            created_at=created_at,
            auto_publish=auto_publish,
            guarantee_strikes=guarantee_strikes,
            guarantee_review_waiting=guarantee_review_waiting,
        )

        marketplace_vendor.additional_properties = d
        return marketplace_vendor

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
