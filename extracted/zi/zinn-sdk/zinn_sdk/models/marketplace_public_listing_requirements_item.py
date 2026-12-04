from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_public_listing_requirements_item_options_item import (
        MarketplacePublicListingRequirementsItemOptionsItem,
    )


T = TypeVar("T", bound="MarketplacePublicListingRequirementsItem")


@_attrs_define
class MarketplacePublicListingRequirementsItem:
    """
    Attributes:
        key (str):
        kind (str):
        label (str):
        help_ (str | Unset):
        unit (str | Unset):
        required (bool | Unset):
        min_ (float | Unset):
        max_ (float | Unset):
        options (list[MarketplacePublicListingRequirementsItemOptionsItem] | Unset):
    """

    key: str
    kind: str
    label: str
    help_: str | Unset = UNSET
    unit: str | Unset = UNSET
    required: bool | Unset = UNSET
    min_: float | Unset = UNSET
    max_: float | Unset = UNSET
    options: list[MarketplacePublicListingRequirementsItemOptionsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        kind = self.kind

        label = self.label

        help_ = self.help_

        unit = self.unit

        required = self.required

        min_ = self.min_

        max_ = self.max_

        options: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.options, Unset):
            options = []
            for options_item_data in self.options:
                options_item = options_item_data.to_dict()
                options.append(options_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "kind": kind,
                "label": label,
            }
        )
        if help_ is not UNSET:
            field_dict["help"] = help_
        if unit is not UNSET:
            field_dict["unit"] = unit
        if required is not UNSET:
            field_dict["required"] = required
        if min_ is not UNSET:
            field_dict["min"] = min_
        if max_ is not UNSET:
            field_dict["max"] = max_
        if options is not UNSET:
            field_dict["options"] = options

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_public_listing_requirements_item_options_item import (
            MarketplacePublicListingRequirementsItemOptionsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        key = d.pop("key")

        kind = d.pop("kind")

        label = d.pop("label")

        help_ = d.pop("help", UNSET)

        unit = d.pop("unit", UNSET)

        required = d.pop("required", UNSET)

        min_ = d.pop("min", UNSET)

        max_ = d.pop("max", UNSET)

        _options = d.pop("options", UNSET)
        options: list[MarketplacePublicListingRequirementsItemOptionsItem] | Unset = UNSET
        if _options is not UNSET:
            options = []
            for options_item_data in _options:
                options_item = MarketplacePublicListingRequirementsItemOptionsItem.from_dict(options_item_data)

                options.append(options_item)

        marketplace_public_listing_requirements_item = cls(
            key=key,
            kind=kind,
            label=label,
            help_=help_,
            unit=unit,
            required=required,
            min_=min_,
            max_=max_,
            options=options,
        )

        marketplace_public_listing_requirements_item.additional_properties = d
        return marketplace_public_listing_requirements_item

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
