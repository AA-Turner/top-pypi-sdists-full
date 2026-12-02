from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_inclusion_item_zinn_asset import MarketplaceInclusionItemZinnAsset
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceInclusionItem")


@_attrs_define
class MarketplaceInclusionItem:
    """
    Attributes:
        label (str):
        required (bool):
        detail (str | Unset):
        zinn_asset (MarketplaceInclusionItemZinnAsset | Unset): `""` for a row the seller wrote; `site`, `domain` or
            `registrant` for a row the platform adds and ticks itself. Clients render those three in the reader's language
            by this key.
        source_locale (str | Unset): On the public listing only: the language the seller wrote this row in when it has
            been translated for the reader, else empty.
    """

    label: str
    required: bool
    detail: str | Unset = UNSET
    zinn_asset: MarketplaceInclusionItemZinnAsset | Unset = UNSET
    source_locale: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        required = self.required

        detail = self.detail

        zinn_asset: str | Unset = UNSET
        if not isinstance(self.zinn_asset, Unset):
            zinn_asset = self.zinn_asset.value

        source_locale = self.source_locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label": label,
                "required": required,
            }
        )
        if detail is not UNSET:
            field_dict["detail"] = detail
        if zinn_asset is not UNSET:
            field_dict["zinn_asset"] = zinn_asset
        if source_locale is not UNSET:
            field_dict["source_locale"] = source_locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        label = d.pop("label")

        required = d.pop("required")

        detail = d.pop("detail", UNSET)

        _zinn_asset = d.pop("zinn_asset", UNSET)
        zinn_asset: MarketplaceInclusionItemZinnAsset | Unset
        if isinstance(_zinn_asset, Unset):
            zinn_asset = UNSET
        else:
            zinn_asset = MarketplaceInclusionItemZinnAsset(_zinn_asset)

        source_locale = d.pop("source_locale", UNSET)

        marketplace_inclusion_item = cls(
            label=label,
            required=required,
            detail=detail,
            zinn_asset=zinn_asset,
            source_locale=source_locale,
        )

        marketplace_inclusion_item.additional_properties = d
        return marketplace_inclusion_item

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
