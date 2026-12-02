from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_word_press_activity_entry import SiteWordPressActivityEntry


T = TypeVar("T", bound="SiteWordPressActivityList")


@_attrs_define
class SiteWordPressActivityList:
    """A site's recent WordPress activity, newest first.

    Attributes:
        data (list[SiteWordPressActivityEntry]):
        window_days (int): How far back this read looked. ⛔ Returned, not assumed — a screen that renders rows without
            stating the window reads as "this is everything". Example: 90.
        limit (int): The most rows one read returns. Example: 100.
    """

    data: list[SiteWordPressActivityEntry]
    window_days: int
    limit: int

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        window_days = self.window_days

        limit = self.limit

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "window_days": window_days,
                "limit": limit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_activity_entry import SiteWordPressActivityEntry  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SiteWordPressActivityEntry.from_dict(data_item_data)

            data.append(data_item)

        window_days = d.pop("window_days")

        limit = d.pop("limit")

        site_word_press_activity_list = cls(
            data=data,
            window_days=window_days,
            limit=limit,
        )

        return site_word_press_activity_list
