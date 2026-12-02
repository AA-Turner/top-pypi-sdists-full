from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminCdnSpendPolicy")


@_attrs_define
class AdminCdnSpendPolicy:
    """
    Attributes:
        observe_only (bool):
        site_cap_micros (int):
        warn_low_pct (int):
        warn_high_pct (int):
        updated_by (str):
        updated_at (datetime.datetime | None):
    """

    observe_only: bool
    site_cap_micros: int
    warn_low_pct: int
    warn_high_pct: int
    updated_by: str
    updated_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        observe_only = self.observe_only

        site_cap_micros = self.site_cap_micros

        warn_low_pct = self.warn_low_pct

        warn_high_pct = self.warn_high_pct

        updated_by = self.updated_by

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "observe_only": observe_only,
                "site_cap_micros": site_cap_micros,
                "warn_low_pct": warn_low_pct,
                "warn_high_pct": warn_high_pct,
                "updated_by": updated_by,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        observe_only = d.pop("observe_only")

        site_cap_micros = d.pop("site_cap_micros")

        warn_low_pct = d.pop("warn_low_pct")

        warn_high_pct = d.pop("warn_high_pct")

        updated_by = d.pop("updated_by")

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        admin_cdn_spend_policy = cls(
            observe_only=observe_only,
            site_cap_micros=site_cap_micros,
            warn_low_pct=warn_low_pct,
            warn_high_pct=warn_high_pct,
            updated_by=updated_by,
            updated_at=updated_at,
        )

        admin_cdn_spend_policy.additional_properties = d
        return admin_cdn_spend_policy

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
