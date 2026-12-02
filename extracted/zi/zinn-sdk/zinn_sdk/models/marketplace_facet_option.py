from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MarketplaceFacetOption")


@_attrs_define
class MarketplaceFacetOption:
    """
    Attributes:
        value (str):
        label (str):
        count (int): How many results carry this value. For a group the buyer has already filtered on, counted with that
            group's OWN predicate removed — otherwise every value they did not tick reads (0) and the filter becomes a dead
            end.
        selected (bool):
    """

    value: str
    label: str
    count: int
    selected: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        value = self.value

        label = self.label

        count = self.count

        selected = self.selected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "value": value,
                "label": label,
                "count": count,
                "selected": selected,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        value = d.pop("value")

        label = d.pop("label")

        count = d.pop("count")

        selected = d.pop("selected")

        marketplace_facet_option = cls(
            value=value,
            label=label,
            count=count,
            selected=selected,
        )

        marketplace_facet_option.additional_properties = d
        return marketplace_facet_option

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
