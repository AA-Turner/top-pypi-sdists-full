from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.transfer_addon_code import TransferAddonCode

T = TypeVar("T", bound="TransferPlatformCatalogueAddonsItem")


@_attrs_define
class TransferPlatformCatalogueAddonsItem:
    """
    Attributes:
        code (TransferAddonCode): `seo_urls` keeps product and category URLs and 301-redirects every old URL;
            `preserve_order_ids` keeps order numbers; `content_images` moves images inside descriptions;
            `customer_passwords` lets customers keep logging in with their password.
        default (bool): Pre-ticked on a new quote.
    """

    code: TransferAddonCode
    default: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        default = self.default

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "default": default,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = TransferAddonCode(d.pop("code"))

        default = d.pop("default")

        transfer_platform_catalogue_addons_item = cls(
            code=code,
            default=default,
        )

        transfer_platform_catalogue_addons_item.additional_properties = d
        return transfer_platform_catalogue_addons_item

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
