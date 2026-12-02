from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_news_subscriber import AdminNewsSubscriber


T = TypeVar("T", bound="ListAdminNewsSubscribersResponse200")


@_attrs_define
class ListAdminNewsSubscribersResponse200:
    """
    Attributes:
        total (int):
        limit (int):
        offset (int):
        data (list[AdminNewsSubscriber]):
    """

    total: int
    limit: int
    offset: int
    data: list[AdminNewsSubscriber]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        limit = self.limit

        offset = self.offset

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "limit": limit,
                "offset": offset,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_news_subscriber import AdminNewsSubscriber  # noqa: PLC0415

        d = dict(src_dict)
        total = d.pop("total")

        limit = d.pop("limit")

        offset = d.pop("offset")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdminNewsSubscriber.from_dict(data_item_data)

            data.append(data_item)

        list_admin_news_subscribers_response_200 = cls(
            total=total,
            limit=limit,
            offset=offset,
            data=data,
        )

        list_admin_news_subscribers_response_200.additional_properties = d
        return list_admin_news_subscribers_response_200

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
