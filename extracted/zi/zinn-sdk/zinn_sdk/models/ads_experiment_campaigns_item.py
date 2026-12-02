from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsExperimentCampaignsItem")


@_attrs_define
class AdsExperimentCampaignsItem:
    """
    Attributes:
        id (str):
        name (str):
        from_micros (int):
        to_micros (int):
    """

    id: str
    name: str
    from_micros: int
    to_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        from_micros = self.from_micros

        to_micros = self.to_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "from_micros": from_micros,
                "to_micros": to_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        from_micros = d.pop("from_micros")

        to_micros = d.pop("to_micros")

        ads_experiment_campaigns_item = cls(
            id=id,
            name=name,
            from_micros=from_micros,
            to_micros=to_micros,
        )

        ads_experiment_campaigns_item.additional_properties = d
        return ads_experiment_campaigns_item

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
