from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteDisk")


@_attrs_define
class SiteDisk:
    """The newest stored disk reading against the site's effective allowance (base plus live grants). `used_mb` is null
    when the site has never been measured — never 0. `limit_mb` is null when the site has no disk allowance (unlimited).

        Attributes:
            used_mb (int | None):
            limit_mb (int | None):
            measured_at (datetime.datetime | None):
    """

    used_mb: int | None
    limit_mb: int | None
    measured_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        used_mb: int | None
        used_mb = self.used_mb

        limit_mb: int | None
        limit_mb = self.limit_mb

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "used_mb": used_mb,
                "limit_mb": limit_mb,
                "measured_at": measured_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_used_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        used_mb = _parse_used_mb(d.pop("used_mb"))

        def _parse_limit_mb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        limit_mb = _parse_limit_mb(d.pop("limit_mb"))

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        site_disk = cls(
            used_mb=used_mb,
            limit_mb=limit_mb,
            measured_at=measured_at,
        )

        site_disk.additional_properties = d
        return site_disk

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
