from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LeadsSearchResultPacksItem")


@_attrs_define
class LeadsSearchResultPacksItem:
    """
    Attributes:
        leads (int):
        unit_price_micros (int): One lead in this pack, millionths of a US dollar.
        total_minor (int): The whole pack in USD cents.
    """

    leads: int
    unit_price_micros: int
    total_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        leads = self.leads

        unit_price_micros = self.unit_price_micros

        total_minor = self.total_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "leads": leads,
                "unit_price_micros": unit_price_micros,
                "total_minor": total_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        leads = d.pop("leads")

        unit_price_micros = d.pop("unit_price_micros")

        total_minor = d.pop("total_minor")

        leads_search_result_packs_item = cls(
            leads=leads,
            unit_price_micros=unit_price_micros,
            total_minor=total_minor,
        )

        leads_search_result_packs_item.additional_properties = d
        return leads_search_result_packs_item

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
