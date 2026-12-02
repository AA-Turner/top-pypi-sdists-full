from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.vendor_state import VendorState
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceVendorUpdate")


@_attrs_define
class MarketplaceVendorUpdate:
    """Any subset. Omitted fields are left alone.

    Attributes:
        state (VendorState | Unset): docs/78 §3.2. `under_review` is the anti-fraud gate, not a formality; `suspended`
            hides live listings while existing orders finish; a `closed` vendor's outstanding balance still pays out.
        display_name (str | Unset):
        contact_email (str | Unset):
        country (str | Unset): P1-157. ISO-3166-1 alpha-2, any case; a typed `UK` is stored as `GB`, an empty string
            clears it, anything else (`GBR`, `ZZ`) is a 422 and nothing on the vendor changes. The change is audit-logged
            with the country before and after.
        auto_publish (bool | Unset): s1006 (owner D56). When on (the default), a listing goes live by itself if the
            seller is KYC-verified and the content-policy scan finds nothing; staff are e-mailed the link and can take it
            down. Both the seller's and the listing type's switch must be on.
        guarantee_strikes_reviewed (bool | Unset): [A291] `true` = a person decided on the seller's third-or-later link-
            guarantee strike (kept, with the owner's yes) and the `guarantee-strikes` staff queue item is answered.
            Suspending or closing the seller answers it too.
    """

    state: VendorState | Unset = UNSET
    display_name: str | Unset = UNSET
    contact_email: str | Unset = UNSET
    country: str | Unset = UNSET
    auto_publish: bool | Unset = UNSET
    guarantee_strikes_reviewed: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state.value

        display_name = self.display_name

        contact_email = self.contact_email

        country = self.country

        auto_publish = self.auto_publish

        guarantee_strikes_reviewed = self.guarantee_strikes_reviewed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if state is not UNSET:
            field_dict["state"] = state
        if display_name is not UNSET:
            field_dict["display_name"] = display_name
        if contact_email is not UNSET:
            field_dict["contact_email"] = contact_email
        if country is not UNSET:
            field_dict["country"] = country
        if auto_publish is not UNSET:
            field_dict["auto_publish"] = auto_publish
        if guarantee_strikes_reviewed is not UNSET:
            field_dict["guarantee_strikes_reviewed"] = guarantee_strikes_reviewed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _state = d.pop("state", UNSET)
        state: VendorState | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = VendorState(_state)

        display_name = d.pop("display_name", UNSET)

        contact_email = d.pop("contact_email", UNSET)

        country = d.pop("country", UNSET)

        auto_publish = d.pop("auto_publish", UNSET)

        guarantee_strikes_reviewed = d.pop("guarantee_strikes_reviewed", UNSET)

        marketplace_vendor_update = cls(
            state=state,
            display_name=display_name,
            contact_email=contact_email,
            country=country,
            auto_publish=auto_publish,
            guarantee_strikes_reviewed=guarantee_strikes_reviewed,
        )

        marketplace_vendor_update.additional_properties = d
        return marketplace_vendor_update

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
