from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.store_people_synced_rejected_item_code import StorePeopleSyncedRejectedItemCode

T = TypeVar("T", bound="StorePeopleSyncedRejectedItem")


@_attrs_define
class StorePeopleSyncedRejectedItem:
    """
    Attributes:
        index (int):
        code (StorePeopleSyncedRejectedItemCode):
    """

    index: int
    code: StorePeopleSyncedRejectedItemCode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        index = self.index

        code = self.code.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "index": index,
                "code": code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        index = d.pop("index")

        code = StorePeopleSyncedRejectedItemCode(d.pop("code"))

        store_people_synced_rejected_item = cls(
            index=index,
            code=code,
        )

        store_people_synced_rejected_item.additional_properties = d
        return store_people_synced_rejected_item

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
