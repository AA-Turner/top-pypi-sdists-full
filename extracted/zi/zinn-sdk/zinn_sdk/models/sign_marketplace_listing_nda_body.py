from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SignMarketplaceListingNdaBody")


@_attrs_define
class SignMarketplaceListingNdaBody:
    """
    Attributes:
        shown_sha256 (str):
        locale (str | Unset):
        org_id (UUID | Unset):
    """

    shown_sha256: str
    locale: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        shown_sha256 = self.shown_sha256

        locale = self.locale

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "shown_sha256": shown_sha256,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        shown_sha256 = d.pop("shown_sha256")

        locale = d.pop("locale", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        sign_marketplace_listing_nda_body = cls(
            shown_sha256=shown_sha256,
            locale=locale,
            org_id=org_id,
        )

        sign_marketplace_listing_nda_body.additional_properties = d
        return sign_marketplace_listing_nda_body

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
