from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteOwnVpsSizesItemZonesItem")


@_attrs_define
class SiteOwnVpsSizesItemZonesItem:
    """
    Attributes:
        zone (str):
        amount_minor (int): Monthly price in minor units.
        currency (str):
        label (str | Unset): The provider's own name for the location (a city or a cloud region), `""` when it states
            none. A screen names the locations it has a translated name for itself and shows this for every other one.
    """

    zone: str
    amount_minor: int
    currency: str
    label: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        zone = self.zone

        amount_minor = self.amount_minor

        currency = self.currency

        label = self.label

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "zone": zone,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )
        if label is not UNSET:
            field_dict["label"] = label

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        zone = d.pop("zone")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        label = d.pop("label", UNSET)

        site_own_vps_sizes_item_zones_item = cls(
            zone=zone,
            amount_minor=amount_minor,
            currency=currency,
            label=label,
        )

        site_own_vps_sizes_item_zones_item.additional_properties = d
        return site_own_vps_sizes_item_zones_item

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
