from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.brand_logo_purpose import BrandLogoPurpose
from ..types import UNSET, Unset

T = TypeVar("T", bound="BrandLogo")


@_attrs_define
class BrandLogo:
    """A stored brand logo. `sha256` is its identity — the digest of the exact bytes — and `logo_url` is where a browser
    fetches it. Both are empty after a delete.

        Attributes:
            logo_url (str):
            sha256 (str):
            purpose (BrandLogoPurpose | Unset): Which mark was stored — echoed back so a caller can confirm.
            content_type (str | Unset):
            width (int | Unset):
            height (int | Unset):
            byte_size (int | Unset):
    """

    logo_url: str
    sha256: str
    purpose: BrandLogoPurpose | Unset = UNSET
    content_type: str | Unset = UNSET
    width: int | Unset = UNSET
    height: int | Unset = UNSET
    byte_size: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        logo_url = self.logo_url

        sha256 = self.sha256

        purpose: str | Unset = UNSET
        if not isinstance(self.purpose, Unset):
            purpose = self.purpose.value

        content_type = self.content_type

        width = self.width

        height = self.height

        byte_size = self.byte_size

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "logo_url": logo_url,
                "sha256": sha256,
            }
        )
        if purpose is not UNSET:
            field_dict["purpose"] = purpose
        if content_type is not UNSET:
            field_dict["content_type"] = content_type
        if width is not UNSET:
            field_dict["width"] = width
        if height is not UNSET:
            field_dict["height"] = height
        if byte_size is not UNSET:
            field_dict["byte_size"] = byte_size

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        logo_url = d.pop("logo_url")

        sha256 = d.pop("sha256")

        _purpose = d.pop("purpose", UNSET)
        purpose: BrandLogoPurpose | Unset
        if isinstance(_purpose, Unset):
            purpose = UNSET
        else:
            purpose = BrandLogoPurpose(_purpose)

        content_type = d.pop("content_type", UNSET)

        width = d.pop("width", UNSET)

        height = d.pop("height", UNSET)

        byte_size = d.pop("byte_size", UNSET)

        brand_logo = cls(
            logo_url=logo_url,
            sha256=sha256,
            purpose=purpose,
            content_type=content_type,
            width=width,
            height=height,
            byte_size=byte_size,
        )

        brand_logo.additional_properties = d
        return brand_logo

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
