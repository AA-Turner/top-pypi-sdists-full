from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_search_stat import MarketplaceSearchStat


T = TypeVar("T", bound="MarketplaceSearchLog")


@_attrs_define
class MarketplaceSearchLog:
    """
    Attributes:
        window_days (int):
        windows (list[int]): The windows this endpoint accepts, served so the UI is not compiled.
        popular (list[MarketplaceSearchStat]):
        zero_result (list[MarketplaceSearchStat]): Phrases that returned nothing, most-disappointed first. ⭐ Every row
            is either a vertical we should stock, a synonym retrieval does not know, or something delisted while people are
            still looking for it — and none of the three is visible from any other telemetry, because all three produce a
            fast, healthy, empty 200.
        vertical (None | str | Unset):
    """

    window_days: int
    windows: list[int]
    popular: list[MarketplaceSearchStat]
    zero_result: list[MarketplaceSearchStat]
    vertical: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        window_days = self.window_days

        windows = self.windows

        popular = []
        for popular_item_data in self.popular:
            popular_item = popular_item_data.to_dict()
            popular.append(popular_item)

        zero_result = []
        for zero_result_item_data in self.zero_result:
            zero_result_item = zero_result_item_data.to_dict()
            zero_result.append(zero_result_item)

        vertical: None | str | Unset
        if isinstance(self.vertical, Unset):
            vertical = UNSET
        else:
            vertical = self.vertical

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "window_days": window_days,
                "windows": windows,
                "popular": popular,
                "zero_result": zero_result,
            }
        )
        if vertical is not UNSET:
            field_dict["vertical"] = vertical

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_search_stat import MarketplaceSearchStat  # noqa: PLC0415

        d = dict(src_dict)
        window_days = d.pop("window_days")

        windows = cast(list[int], d.pop("windows"))

        popular = []
        _popular = d.pop("popular")
        for popular_item_data in _popular:
            popular_item = MarketplaceSearchStat.from_dict(popular_item_data)

            popular.append(popular_item)

        zero_result = []
        _zero_result = d.pop("zero_result")
        for zero_result_item_data in _zero_result:
            zero_result_item = MarketplaceSearchStat.from_dict(zero_result_item_data)

            zero_result.append(zero_result_item)

        def _parse_vertical(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        vertical = _parse_vertical(d.pop("vertical", UNSET))

        marketplace_search_log = cls(
            window_days=window_days,
            windows=windows,
            popular=popular,
            zero_result=zero_result,
            vertical=vertical,
        )

        marketplace_search_log.additional_properties = d
        return marketplace_search_log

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
