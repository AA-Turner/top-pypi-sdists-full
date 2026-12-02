from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.storage_bucket import StorageBucket
    from ..models.storage_usage import StorageUsage


T = TypeVar("T", bound="ListStorageBucketsResponse200")


@_attrs_define
class ListStorageBucketsResponse200:
    """
    Attributes:
        items (list[StorageBucket]):
        usage (StorageUsage):
    """

    items: list[StorageBucket]
    usage: StorageUsage
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        usage = self.usage.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "usage": usage,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.storage_bucket import StorageBucket  # noqa: PLC0415
        from ..models.storage_usage import StorageUsage  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = StorageBucket.from_dict(items_item_data)

            items.append(items_item)

        usage = StorageUsage.from_dict(d.pop("usage"))

        list_storage_buckets_response_200 = cls(
            items=items,
            usage=usage,
        )

        list_storage_buckets_response_200.additional_properties = d
        return list_storage_buckets_response_200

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
