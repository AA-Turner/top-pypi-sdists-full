from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.create_site_word_press_network_site_response_201_data_item import (
        CreateSiteWordPressNetworkSiteResponse201DataItem,
    )


T = TypeVar("T", bound="CreateSiteWordPressNetworkSiteResponse201")


@_attrs_define
class CreateSiteWordPressNetworkSiteResponse201:
    """
    Attributes:
        is_multisite (bool):
        blog_id (int):  Example: 3.
        data (list[CreateSiteWordPressNetworkSiteResponse201DataItem]):
    """

    is_multisite: bool
    blog_id: int
    data: list[CreateSiteWordPressNetworkSiteResponse201DataItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        is_multisite = self.is_multisite

        blog_id = self.blog_id

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "is_multisite": is_multisite,
                "blog_id": blog_id,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.create_site_word_press_network_site_response_201_data_item import (
            CreateSiteWordPressNetworkSiteResponse201DataItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        is_multisite = d.pop("is_multisite")

        blog_id = d.pop("blog_id")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = CreateSiteWordPressNetworkSiteResponse201DataItem.from_dict(data_item_data)

            data.append(data_item)

        create_site_word_press_network_site_response_201 = cls(
            is_multisite=is_multisite,
            blog_id=blog_id,
            data=data,
        )

        create_site_word_press_network_site_response_201.additional_properties = d
        return create_site_word_press_network_site_response_201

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
