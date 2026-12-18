from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_traffic_stop_hold_summary import ComputeTrafficStopHoldSummary


T = TypeVar("T", bound="ComputeTrafficStatus")


@_attrs_define
class ComputeTrafficStatus:
    """
    Attributes:
        period (str):
        used_gb_milli (int | None): Thousandths of a GB; null = no reading yet.
        allowance_gb_milli (int | None): -1 = unlimited; null = no reading yet.
        packs_gb (int):
        cap_gb_milli (int | None): C, this month's allowance (100 % on every screen).
        packs_sold (bool):
        reset_at (datetime.datetime): When the allowance resets and packs expire (UTC).
        days_left (int): Whole days until reset_at, rounded up.
        stopped (bool): The traffic cap has powered this server off.
        run_out_at (datetime.datetime | None): Forecast run-out before the reset; null = on track or no forecast.
        hold (ComputeTrafficStopHoldSummary | None):
    """

    period: str
    used_gb_milli: int | None
    allowance_gb_milli: int | None
    packs_gb: int
    cap_gb_milli: int | None
    packs_sold: bool
    reset_at: datetime.datetime
    days_left: int
    stopped: bool
    run_out_at: datetime.datetime | None
    hold: ComputeTrafficStopHoldSummary | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_traffic_stop_hold_summary import ComputeTrafficStopHoldSummary  # noqa: PLC0415

        period = self.period

        used_gb_milli: int | None
        used_gb_milli = self.used_gb_milli

        allowance_gb_milli: int | None
        allowance_gb_milli = self.allowance_gb_milli

        packs_gb = self.packs_gb

        cap_gb_milli: int | None
        cap_gb_milli = self.cap_gb_milli

        packs_sold = self.packs_sold

        reset_at = self.reset_at.isoformat()

        days_left = self.days_left

        stopped = self.stopped

        run_out_at: None | str
        if isinstance(self.run_out_at, datetime.datetime):
            run_out_at = self.run_out_at.isoformat()
        else:
            run_out_at = self.run_out_at

        hold: dict[str, Any] | None
        if isinstance(self.hold, ComputeTrafficStopHoldSummary):
            hold = self.hold.to_dict()
        else:
            hold = self.hold

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "period": period,
                "used_gb_milli": used_gb_milli,
                "allowance_gb_milli": allowance_gb_milli,
                "packs_gb": packs_gb,
                "cap_gb_milli": cap_gb_milli,
                "packs_sold": packs_sold,
                "reset_at": reset_at,
                "days_left": days_left,
                "stopped": stopped,
                "run_out_at": run_out_at,
                "hold": hold,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_traffic_stop_hold_summary import ComputeTrafficStopHoldSummary  # noqa: PLC0415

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

        reset_at = datetime.datetime.fromisoformat(d.pop("reset_at"))

        days_left = d.pop("days_left")

        stopped = d.pop("stopped")

        def _parse_run_out_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                run_out_at_type_0 = datetime.datetime.fromisoformat(data)

                return run_out_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        run_out_at = _parse_run_out_at(d.pop("run_out_at"))

        def _parse_hold(data: object) -> ComputeTrafficStopHoldSummary | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                hold_type_0 = ComputeTrafficStopHoldSummary.from_dict(data)

                return hold_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeTrafficStopHoldSummary | None, data)

        hold = _parse_hold(d.pop("hold"))

        compute_traffic_status = cls(
            period=period,
            used_gb_milli=used_gb_milli,
            allowance_gb_milli=allowance_gb_milli,
            packs_gb=packs_gb,
            cap_gb_milli=cap_gb_milli,
            packs_sold=packs_sold,
            reset_at=reset_at,
            days_left=days_left,
            stopped=stopped,
            run_out_at=run_out_at,
            hold=hold,
        )

        return compute_traffic_status
