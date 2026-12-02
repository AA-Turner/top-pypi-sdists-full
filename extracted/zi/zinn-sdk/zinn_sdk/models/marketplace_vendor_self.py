from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.vendor_state import VendorState

T = TypeVar("T", bound="MarketplaceVendorSelf")


@_attrs_define
class MarketplaceVendorSelf:
    """The seller's own view of their vendor row.

    Attributes:
        id (UUID):
        display_name (str):
        contact_email (str):
        country (str):
        state (VendorState): docs/78 §3.2. `under_review` is the anti-fraud gate, not a formality; `suspended` hides
            live listings while existing orders finish; a `closed` vendor's outstanding balance still pays out.
        created_at (datetime.datetime):
    """

    id: UUID
    display_name: str
    contact_email: str
    country: str
    state: VendorState
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        display_name = self.display_name

        contact_email = self.contact_email

        country = self.country

        state = self.state.value

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "display_name": display_name,
                "contact_email": contact_email,
                "country": country,
                "state": state,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        display_name = d.pop("display_name")

        contact_email = d.pop("contact_email")

        country = d.pop("country")

        state = VendorState(d.pop("state"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        marketplace_vendor_self = cls(
            id=id,
            display_name=display_name,
            contact_email=contact_email,
            country=country,
            state=state,
            created_at=created_at,
        )

        marketplace_vendor_self.additional_properties = d
        return marketplace_vendor_self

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
