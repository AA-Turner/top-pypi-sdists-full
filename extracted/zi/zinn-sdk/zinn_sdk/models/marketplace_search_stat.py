from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceSearchStat")


@_attrs_define
class MarketplaceSearchStat:
    """
    Attributes:
        text (str): The phrase as a buyer most recently typed it, not the folded form.
        locale (str):
        searches (int):
        zero_results (int): How many of those searches returned nothing at all.
        zero_rate (float):
        average_results (float):
        average_ms (int):
        last_seen_at (datetime.datetime | None | Unset):
    """

    text: str
    locale: str
    searches: int
    zero_results: int
    zero_rate: float
    average_results: float
    average_ms: int
    last_seen_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        text = self.text

        locale = self.locale

        searches = self.searches

        zero_results = self.zero_results

        zero_rate = self.zero_rate

        average_results = self.average_results

        average_ms = self.average_ms

        last_seen_at: None | str | Unset
        if isinstance(self.last_seen_at, Unset):
            last_seen_at = UNSET
        elif isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "text": text,
                "locale": locale,
                "searches": searches,
                "zero_results": zero_results,
                "zero_rate": zero_rate,
                "average_results": average_results,
                "average_ms": average_ms,
            }
        )
        if last_seen_at is not UNSET:
            field_dict["last_seen_at"] = last_seen_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        text = d.pop("text")

        locale = d.pop("locale")

        searches = d.pop("searches")

        zero_results = d.pop("zero_results")

        zero_rate = d.pop("zero_rate")

        average_results = d.pop("average_results")

        average_ms = d.pop("average_ms")

        def _parse_last_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at", UNSET))

        marketplace_search_stat = cls(
            text=text,
            locale=locale,
            searches=searches,
            zero_results=zero_results,
            zero_rate=zero_rate,
            average_results=average_results,
            average_ms=average_ms,
            last_seen_at=last_seen_at,
        )

        marketplace_search_stat.additional_properties = d
        return marketplace_search_stat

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
