from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceVendorCreate")


@_attrs_define
class MarketplaceVendorCreate:
    """
    Attributes:
        org_id (UUID):
        display_name (str | Unset): Defaults to the organization's own name.
        contact_email (str | Unset):
        country (str | Unset): ISO-3166-1 alpha-2; `UK` is stored as `GB`; any other non-ISO value is a 422 (P1-157).
            Example: DE.
        is_first_party (bool | Unset): Refused if a first-party vendor already exists.
    """

    org_id: UUID
    display_name: str | Unset = UNSET
    contact_email: str | Unset = UNSET
    country: str | Unset = UNSET
    is_first_party: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        display_name = self.display_name

        contact_email = self.contact_email

        country = self.country

        is_first_party = self.is_first_party

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
            }
        )
        if display_name is not UNSET:
            field_dict["display_name"] = display_name
        if contact_email is not UNSET:
            field_dict["contact_email"] = contact_email
        if country is not UNSET:
            field_dict["country"] = country
        if is_first_party is not UNSET:
            field_dict["is_first_party"] = is_first_party

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        display_name = d.pop("display_name", UNSET)

        contact_email = d.pop("contact_email", UNSET)

        country = d.pop("country", UNSET)

        is_first_party = d.pop("is_first_party", UNSET)

        marketplace_vendor_create = cls(
            org_id=org_id,
            display_name=display_name,
            contact_email=contact_email,
            country=country,
            is_first_party=is_first_party,
        )

        marketplace_vendor_create.additional_properties = d
        return marketplace_vendor_create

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
