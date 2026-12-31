from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.word_press_component_count import WordPressComponentCount


T = TypeVar("T", bound="WordPressComponentCountList")


@_attrs_define
class WordPressComponentCountList:
    """Every plugin or theme across the estate, and how much of it was read.

    Attributes:
        data (list[WordPressComponentCount]):
        sites_total (int): WordPress sites in scope.
        sites_read (int): Sites the counts rest on.
        sites_never_read (int): Sites nobody has read yet. They are not in any count above.
        oldest_read_at (datetime.datetime | None): When the oldest of the readings was taken.
    """

    data: list[WordPressComponentCount]
    sites_total: int
    sites_read: int
    sites_never_read: int
    oldest_read_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        sites_total = self.sites_total

        sites_read = self.sites_read

        sites_never_read = self.sites_never_read

        oldest_read_at: None | str
        if isinstance(self.oldest_read_at, datetime.datetime):
            oldest_read_at = self.oldest_read_at.isoformat()
        else:
            oldest_read_at = self.oldest_read_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "sites_total": sites_total,
                "sites_read": sites_read,
                "sites_never_read": sites_never_read,
                "oldest_read_at": oldest_read_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.word_press_component_count import WordPressComponentCount  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = WordPressComponentCount.from_dict(data_item_data)

            data.append(data_item)

        sites_total = d.pop("sites_total")

        sites_read = d.pop("sites_read")

        sites_never_read = d.pop("sites_never_read")

        def _parse_oldest_read_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                oldest_read_at_type_0 = datetime.datetime.fromisoformat(data)

                return oldest_read_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        oldest_read_at = _parse_oldest_read_at(d.pop("oldest_read_at"))

        word_press_component_count_list = cls(
            data=data,
            sites_total=sites_total,
            sites_read=sites_read,
            sites_never_read=sites_never_read,
            oldest_read_at=oldest_read_at,
        )

        word_press_component_count_list.additional_properties = d
        return word_press_component_count_list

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
