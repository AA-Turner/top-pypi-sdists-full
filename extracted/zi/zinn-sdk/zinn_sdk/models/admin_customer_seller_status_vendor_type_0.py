from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.vendor_state import VendorState

T = TypeVar("T", bound="AdminCustomerSellerStatusVendorType0")


@_attrs_define
class AdminCustomerSellerStatusVendorType0:
    """
    Attributes:
        id (UUID):
        display_name (str):
        state (VendorState): docs/78 §3.2. `under_review` is the anti-fraud gate, not a formality; `suspended` hides
            live listings while existing orders finish; a `closed` vendor's outstanding balance still pays out.
        is_first_party (bool):
    """

    id: UUID
    display_name: str
    state: VendorState
    is_first_party: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        display_name = self.display_name

        state = self.state.value

        is_first_party = self.is_first_party

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "display_name": display_name,
                "state": state,
                "is_first_party": is_first_party,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        display_name = d.pop("display_name")

        state = VendorState(d.pop("state"))

        is_first_party = d.pop("is_first_party")

        admin_customer_seller_status_vendor_type_0 = cls(
            id=id,
            display_name=display_name,
            state=state,
            is_first_party=is_first_party,
        )

        admin_customer_seller_status_vendor_type_0.additional_properties = d
        return admin_customer_seller_status_vendor_type_0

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
