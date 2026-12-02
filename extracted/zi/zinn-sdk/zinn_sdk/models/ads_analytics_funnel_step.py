from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_funnel_step_step import AdsAnalyticsFunnelStepStep

T = TypeVar("T", bound="AdsAnalyticsFunnelStep")


@_attrs_define
class AdsAnalyticsFunnelStep:
    """
    Attributes:
        step (AdsAnalyticsFunnelStepStep):
        count_milli (int | None): Thousandths (a network may report part conversions). `null` on `paid` when the first-
            party side cannot be read for these filters or no account has a first-party source.
        rate_bp (int | None): This step over the step before it, in basis points. `null` on the first step, with nothing
            before, and on `paid` while an account with figures in the period has no first-party source.
    """

    step: AdsAnalyticsFunnelStepStep
    count_milli: int | None
    rate_bp: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        step = self.step.value

        count_milli: int | None
        count_milli = self.count_milli

        rate_bp: int | None
        rate_bp = self.rate_bp

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "step": step,
                "count_milli": count_milli,
                "rate_bp": rate_bp,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        step = AdsAnalyticsFunnelStepStep(d.pop("step"))

        def _parse_count_milli(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        count_milli = _parse_count_milli(d.pop("count_milli"))

        def _parse_rate_bp(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        rate_bp = _parse_rate_bp(d.pop("rate_bp"))

        ads_analytics_funnel_step = cls(
            step=step,
            count_milli=count_milli,
            rate_bp=rate_bp,
        )

        ads_analytics_funnel_step.additional_properties = d
        return ads_analytics_funnel_step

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
