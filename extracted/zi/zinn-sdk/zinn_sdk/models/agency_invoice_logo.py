from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyInvoiceLogo")


@_attrs_define
class AgencyInvoiceLogo:
    """
    Attributes:
        logo_sha256 (str): The content digest. ⛔ Not a URL — the invoice renderer inlines the bytes as a `data:` URI and
            follows no external reference at render time.
        width (int | Unset):
        height (int | Unset):
        byte_size (int | Unset):
    """

    logo_sha256: str
    width: int | Unset = UNSET
    height: int | Unset = UNSET
    byte_size: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        logo_sha256 = self.logo_sha256

        width = self.width

        height = self.height

        byte_size = self.byte_size

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "logo_sha256": logo_sha256,
            }
        )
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
        logo_sha256 = d.pop("logo_sha256")

        width = d.pop("width", UNSET)

        height = d.pop("height", UNSET)

        byte_size = d.pop("byte_size", UNSET)

        agency_invoice_logo = cls(
            logo_sha256=logo_sha256,
            width=width,
            height=height,
            byte_size=byte_size,
        )

        agency_invoice_logo.additional_properties = d
        return agency_invoice_logo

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
