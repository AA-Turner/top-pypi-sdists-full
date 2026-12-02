from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsSiteTagShield")


@_attrs_define
class AdsSiteTagShield:
    """What the click shield has seen through this tag (SHIELDTAG, docs/1006.d/features/za-316-shieldtag.md): when the last
    paid-click landing beacon arrived and the clicks scored from it in 30 days. Set on the list and the single read; the
    tag protects a site we do not host as soon as it is installed and the organisation has the shield.

        Attributes:
            last_landing_at (datetime.datetime | None):
            clicks_30d (int):
            suspected_30d (int):
    """

    last_landing_at: datetime.datetime | None
    clicks_30d: int
    suspected_30d: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        last_landing_at: None | str
        if isinstance(self.last_landing_at, datetime.datetime):
            last_landing_at = self.last_landing_at.isoformat()
        else:
            last_landing_at = self.last_landing_at

        clicks_30d = self.clicks_30d

        suspected_30d = self.suspected_30d

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "last_landing_at": last_landing_at,
                "clicks_30d": clicks_30d,
                "suspected_30d": suspected_30d,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_last_landing_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_landing_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_landing_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_landing_at = _parse_last_landing_at(d.pop("last_landing_at"))

        clicks_30d = d.pop("clicks_30d")

        suspected_30d = d.pop("suspected_30d")

        ads_site_tag_shield = cls(
            last_landing_at=last_landing_at,
            clicks_30d=clicks_30d,
            suspected_30d=suspected_30d,
        )

        ads_site_tag_shield.additional_properties = d
        return ads_site_tag_shield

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
