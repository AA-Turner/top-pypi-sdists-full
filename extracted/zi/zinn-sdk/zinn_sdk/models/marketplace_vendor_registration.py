from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceVendorRegistration")


@_attrs_define
class MarketplaceVendorRegistration:
    """
    Attributes:
        display_name (str): The name buyers see. Required.
        contact_email (str | Unset):
        country (str | Unset): ISO-3166-1 alpha-2. Example: GB.
        org_id (UUID | Unset): The organisation to register (D51530). Beats `X-Zinn-Org`; must be in the caller's scope
            or the call is `403`. Omit it on a single-organisation account.
    """

    display_name: str
    contact_email: str | Unset = UNSET
    country: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        display_name = self.display_name

        contact_email = self.contact_email

        country = self.country

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "display_name": display_name,
            }
        )
        if contact_email is not UNSET:
            field_dict["contact_email"] = contact_email
        if country is not UNSET:
            field_dict["country"] = country
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        display_name = d.pop("display_name")

        contact_email = d.pop("contact_email", UNSET)

        country = d.pop("country", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        marketplace_vendor_registration = cls(
            display_name=display_name,
            contact_email=contact_email,
            country=country,
            org_id=org_id,
        )

        marketplace_vendor_registration.additional_properties = d
        return marketplace_vendor_registration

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
