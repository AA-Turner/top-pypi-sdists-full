from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="UndoAdsRuleRunResponse202Data")


@_attrs_define
class UndoAdsRuleRunResponse202Data:
    """
    Attributes:
        count (int):
        change_ids (list[UUID]):
    """

    count: int
    change_ids: list[UUID]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        change_ids = []
        for change_ids_item_data in self.change_ids:
            change_ids_item = str(change_ids_item_data)
            change_ids.append(change_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "count": count,
                "change_ids": change_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        count = d.pop("count")

        change_ids = []
        _change_ids = d.pop("change_ids")
        for change_ids_item_data in _change_ids:
            change_ids_item = UUID(change_ids_item_data)

            change_ids.append(change_ids_item)

        undo_ads_rule_run_response_202_data = cls(
            count=count,
            change_ids=change_ids,
        )

        undo_ads_rule_run_response_202_data.additional_properties = d
        return undo_ads_rule_run_response_202_data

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
