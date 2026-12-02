from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_found_rival_source import AdsFoundRivalSource
from ..models.ads_found_rival_status import AdsFoundRivalStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsFoundRival")


@_attrs_define
class AdsFoundRival:
    """za-73: a competitor this account's own searches (or a brand bidder Auction Insights named) point at, that nobody
    added. Added, it joins the competitor list: its ad groups are proposed and no ad may name it. Dismissed, it is never
    suggested again.

        Attributes:
            name (str):
            status (AdsFoundRivalStatus):
            source (AdsFoundRivalSource):
            impressions (int):
            clicks (int):
            examples (list[str]): Up to three comparison searches that named it.
            first_seen_at (datetime.datetime | None | Unset):
            decided_at (datetime.datetime | None | Unset):
    """

    name: str
    status: AdsFoundRivalStatus
    source: AdsFoundRivalSource
    impressions: int
    clicks: int
    examples: list[str]
    first_seen_at: datetime.datetime | None | Unset = UNSET
    decided_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        status = self.status.value

        source = self.source.value

        impressions = self.impressions

        clicks = self.clicks

        examples = self.examples

        first_seen_at: None | str | Unset
        if isinstance(self.first_seen_at, Unset):
            first_seen_at = UNSET
        elif isinstance(self.first_seen_at, datetime.datetime):
            first_seen_at = self.first_seen_at.isoformat()
        else:
            first_seen_at = self.first_seen_at

        decided_at: None | str | Unset
        if isinstance(self.decided_at, Unset):
            decided_at = UNSET
        elif isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "status": status,
                "source": source,
                "impressions": impressions,
                "clicks": clicks,
                "examples": examples,
            }
        )
        if first_seen_at is not UNSET:
            field_dict["first_seen_at"] = first_seen_at
        if decided_at is not UNSET:
            field_dict["decided_at"] = decided_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        status = AdsFoundRivalStatus(d.pop("status"))

        source = AdsFoundRivalSource(d.pop("source"))

        impressions = d.pop("impressions")

        clicks = d.pop("clicks")

        examples = cast(list[str], d.pop("examples"))

        def _parse_first_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        first_seen_at = _parse_first_seen_at(d.pop("first_seen_at", UNSET))

        def _parse_decided_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        decided_at = _parse_decided_at(d.pop("decided_at", UNSET))

        ads_found_rival = cls(
            name=name,
            status=status,
            source=source,
            impressions=impressions,
            clicks=clicks,
            examples=examples,
            first_seen_at=first_seen_at,
            decided_at=decided_at,
        )

        ads_found_rival.additional_properties = d
        return ads_found_rival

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
