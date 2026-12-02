from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_account_checks_reconcile_google_type_0_status import AdsAccountChecksReconcileGoogleType0Status

T = TypeVar("T", bound="AdsAccountChecksReconcileGoogleType0")


@_attrs_define
class AdsAccountChecksReconcileGoogleType0:
    """The latest tracking check; null = none has run yet.

    Attributes:
        day (datetime.date):
        window_start (datetime.date):
        window_end (datetime.date):
        status (AdsAccountChecksReconcileGoogleType0Status):
        real (int):
        credited (int | None):
        gap_pct (int | None):
    """

    day: datetime.date
    window_start: datetime.date
    window_end: datetime.date
    status: AdsAccountChecksReconcileGoogleType0Status
    real: int
    credited: int | None
    gap_pct: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        window_start = self.window_start.isoformat()

        window_end = self.window_end.isoformat()

        status = self.status.value

        real = self.real

        credited: int | None
        credited = self.credited

        gap_pct: int | None
        gap_pct = self.gap_pct

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "window_start": window_start,
                "window_end": window_end,
                "status": status,
                "real": real,
                "credited": credited,
                "gap_pct": gap_pct,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        window_start = datetime.date.fromisoformat(d.pop("window_start"))

        window_end = datetime.date.fromisoformat(d.pop("window_end"))

        status = AdsAccountChecksReconcileGoogleType0Status(d.pop("status"))

        real = d.pop("real")

        def _parse_credited(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        credited = _parse_credited(d.pop("credited"))

        def _parse_gap_pct(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        gap_pct = _parse_gap_pct(d.pop("gap_pct"))

        ads_account_checks_reconcile_google_type_0 = cls(
            day=day,
            window_start=window_start,
            window_end=window_end,
            status=status,
            real=real,
            credited=credited,
            gap_pct=gap_pct,
        )

        ads_account_checks_reconcile_google_type_0.additional_properties = d
        return ads_account_checks_reconcile_google_type_0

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
