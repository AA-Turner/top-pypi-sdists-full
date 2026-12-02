from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_zaraz_drift_item_area import AdsZarazDriftItemArea
from ..models.ads_zaraz_drift_item_change import AdsZarazDriftItemChange

T = TypeVar("T", bound="AdsZarazDriftItem")


@_attrs_define
class AdsZarazDriftItem:
    """
    Attributes:
        area (AdsZarazDriftItemArea):
        key (str):
        name (str):
        change (AdsZarazDriftItemChange):
        managed (bool): A `zinn_*` part (written by Zinn® Ads).
    """

    area: AdsZarazDriftItemArea
    key: str
    name: str
    change: AdsZarazDriftItemChange
    managed: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        area = self.area.value

        key = self.key

        name = self.name

        change = self.change.value

        managed = self.managed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "area": area,
                "key": key,
                "name": name,
                "change": change,
                "managed": managed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        area = AdsZarazDriftItemArea(d.pop("area"))

        key = d.pop("key")

        name = d.pop("name")

        change = AdsZarazDriftItemChange(d.pop("change"))

        managed = d.pop("managed")

        ads_zaraz_drift_item = cls(
            area=area,
            key=key,
            name=name,
            change=change,
            managed=managed,
        )

        ads_zaraz_drift_item.additional_properties = d
        return ads_zaraz_drift_item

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
