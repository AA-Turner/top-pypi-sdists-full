from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeTrafficStatus")


@_attrs_define
class ComputeTrafficStatus:
    """
    Attributes:
        period (str):
        used_gb_milli (int | None): Thousandths of a GB; null = no reading yet.
        allowance_gb_milli (int | None): -1 = unlimited; null = no reading yet.
        packs_gb (int):
        cap_gb_milli (int | None):
        packs_sold (bool):
    """

    period: str
    used_gb_milli: int | None
    allowance_gb_milli: int | None
    packs_gb: int
    cap_gb_milli: int | None
    packs_sold: bool

    def to_dict(self) -> dict[str, Any]:
        period = self.period

        used_gb_milli: int | None
        used_gb_milli = self.used_gb_milli

        allowance_gb_milli: int | None
        allowance_gb_milli = self.allowance_gb_milli

        packs_gb = self.packs_gb

        cap_gb_milli: int | None
        cap_gb_milli = self.cap_gb_milli

        packs_sold = self.packs_sold

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "period": period,
                "used_gb_milli": used_gb_milli,
                "allowance_gb_milli": allowance_gb_milli,
                "packs_gb": packs_gb,
                "cap_gb_milli": cap_gb_milli,
                "packs_sold": packs_sold,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        period = d.pop("period")

        def _parse_used_gb_milli(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        used_gb_milli = _parse_used_gb_milli(d.pop("used_gb_milli"))

        def _parse_allowance_gb_milli(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        allowance_gb_milli = _parse_allowance_gb_milli(d.pop("allowance_gb_milli"))

        packs_gb = d.pop("packs_gb")

        def _parse_cap_gb_milli(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cap_gb_milli = _parse_cap_gb_milli(d.pop("cap_gb_milli"))

        packs_sold = d.pop("packs_sold")

        compute_traffic_status = cls(
            period=period,
            used_gb_milli=used_gb_milli,
            allowance_gb_milli=allowance_gb_milli,
            packs_gb=packs_gb,
            cap_gb_milli=cap_gb_milli,
            packs_sold=packs_sold,
        )

        return compute_traffic_status
