from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SignMarketplaceListingNdaResponse201")


@_attrs_define
class SignMarketplaceListingNdaResponse201:
    """
    Attributes:
        signed (bool):
        signed_at (datetime.datetime):
        template_version (int):
        locale (str):
    """

    signed: bool
    signed_at: datetime.datetime
    template_version: int
    locale: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        signed = self.signed

        signed_at = self.signed_at.isoformat()

        template_version = self.template_version

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "signed": signed,
                "signed_at": signed_at,
                "template_version": template_version,
                "locale": locale,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        signed = d.pop("signed")

        signed_at = datetime.datetime.fromisoformat(d.pop("signed_at"))

        template_version = d.pop("template_version")

        locale = d.pop("locale")

        sign_marketplace_listing_nda_response_201 = cls(
            signed=signed,
            signed_at=signed_at,
            template_version=template_version,
            locale=locale,
        )

        sign_marketplace_listing_nda_response_201.additional_properties = d
        return sign_marketplace_listing_nda_response_201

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
