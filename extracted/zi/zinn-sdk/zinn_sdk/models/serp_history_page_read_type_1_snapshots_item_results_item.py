from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SerpHistoryPageReadType1SnapshotsItemResultsItem")


@_attrs_define
class SerpHistoryPageReadType1SnapshotsItemResultsItem:
    """
    Attributes:
        position (int):
        domain (str):
        url (str):
        title (str):
    """

    position: int
    domain: str
    url: str
    title: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        position = self.position

        domain = self.domain

        url = self.url

        title = self.title

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "position": position,
                "domain": domain,
                "url": url,
                "title": title,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        position = d.pop("position")

        domain = d.pop("domain")

        url = d.pop("url")

        title = d.pop("title")

        serp_history_page_read_type_1_snapshots_item_results_item = cls(
            position=position,
            domain=domain,
            url=url,
            title=title,
        )

        serp_history_page_read_type_1_snapshots_item_results_item.additional_properties = d
        return serp_history_page_read_type_1_snapshots_item_results_item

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
