from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAllowanceMeter")


@_attrs_define
class SeoAllowanceMeter:
    """One allowance axis. `metered: false` means this organisation is not metered on it — the product is not held, or
    arrives only in a hosting plan and keeps the pay-per-run model (`cap` and `remaining` are then `null`). `resets_at`
    is set for a monthly axis (the first instant of next month, UTC) and `null` for a standing one.

        Attributes:
            metered (bool):
            cap (int | None):
            used (int):
            remaining (int | None):
            resets_at (datetime.datetime | None):
    """

    metered: bool
    cap: int | None
    used: int
    remaining: int | None
    resets_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        metered = self.metered

        cap: int | None
        cap = self.cap

        used = self.used

        remaining: int | None
        remaining = self.remaining

        resets_at: None | str
        if isinstance(self.resets_at, datetime.datetime):
            resets_at = self.resets_at.isoformat()
        else:
            resets_at = self.resets_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "metered": metered,
                "cap": cap,
                "used": used,
                "remaining": remaining,
                "resets_at": resets_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        metered = d.pop("metered")

        def _parse_cap(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cap = _parse_cap(d.pop("cap"))

        used = d.pop("used")

        def _parse_remaining(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        remaining = _parse_remaining(d.pop("remaining"))

        def _parse_resets_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resets_at_type_0 = datetime.datetime.fromisoformat(data)

                return resets_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        resets_at = _parse_resets_at(d.pop("resets_at"))

        seo_allowance_meter = cls(
            metered=metered,
            cap=cap,
            used=used,
            remaining=remaining,
            resets_at=resets_at,
        )

        seo_allowance_meter.additional_properties = d
        return seo_allowance_meter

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
