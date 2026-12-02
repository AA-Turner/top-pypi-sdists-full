from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="FxStatus")


@_attrs_define
class FxStatus:
    """Health of the FX rate pipeline that every non-USD price converts through.

    Attributes:
        last_refresh_at (datetime.datetime | None): When the newest stored rate was fetched; `null` when no rate has
            ever been stored.
        provider (str): The FX feed behind the current table (`exchangerate_api` / `frankfurter`), or `unknown` when
            nothing has ever run — never a guess at the configured driver.
        rate_count (int):
        stale (bool): The newest stored rate is older than two hours (one missed hourly run plus headroom), or there are
            no rates at all.
        last_error (None | str): The error from the most recent refresh attempt, and only when that attempt failed. A
            failure followed by a success is history, not a live warning.
    """

    last_refresh_at: datetime.datetime | None
    provider: str
    rate_count: int
    stale: bool
    last_error: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        last_refresh_at: None | str
        if isinstance(self.last_refresh_at, datetime.datetime):
            last_refresh_at = self.last_refresh_at.isoformat()
        else:
            last_refresh_at = self.last_refresh_at

        provider = self.provider

        rate_count = self.rate_count

        stale = self.stale

        last_error: None | str
        last_error = self.last_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "last_refresh_at": last_refresh_at,
                "provider": provider,
                "rate_count": rate_count,
                "stale": stale,
                "last_error": last_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_last_refresh_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_refresh_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_refresh_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_refresh_at = _parse_last_refresh_at(d.pop("last_refresh_at"))

        provider = d.pop("provider")

        rate_count = d.pop("rate_count")

        stale = d.pop("stale")

        def _parse_last_error(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        last_error = _parse_last_error(d.pop("last_error"))

        fx_status = cls(
            last_refresh_at=last_refresh_at,
            provider=provider,
            rate_count=rate_count,
            stale=stale,
            last_error=last_error,
        )

        fx_status.additional_properties = d
        return fx_status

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
