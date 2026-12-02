from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.uptime_vitals_point_source import UptimeVitalsPointSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="UptimeVitalsPoint")


@_attrs_define
class UptimeVitalsPoint:
    """
    Attributes:
        measured_at (datetime.datetime):
        source (UptimeVitalsPointSource):
        performance_score (int | None | Unset):
        lcp_ms (int | None | Unset):
        cls_milli (int | None | Unset):
        inp_ms (int | None | Unset):
        ttfb_ms (int | None | Unset):
    """

    measured_at: datetime.datetime
    source: UptimeVitalsPointSource
    performance_score: int | None | Unset = UNSET
    lcp_ms: int | None | Unset = UNSET
    cls_milli: int | None | Unset = UNSET
    inp_ms: int | None | Unset = UNSET
    ttfb_ms: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        measured_at = self.measured_at.isoformat()

        source = self.source.value

        performance_score: int | None | Unset
        if isinstance(self.performance_score, Unset):
            performance_score = UNSET
        else:
            performance_score = self.performance_score

        lcp_ms: int | None | Unset
        if isinstance(self.lcp_ms, Unset):
            lcp_ms = UNSET
        else:
            lcp_ms = self.lcp_ms

        cls_milli: int | None | Unset
        if isinstance(self.cls_milli, Unset):
            cls_milli = UNSET
        else:
            cls_milli = self.cls_milli

        inp_ms: int | None | Unset
        if isinstance(self.inp_ms, Unset):
            inp_ms = UNSET
        else:
            inp_ms = self.inp_ms

        ttfb_ms: int | None | Unset
        if isinstance(self.ttfb_ms, Unset):
            ttfb_ms = UNSET
        else:
            ttfb_ms = self.ttfb_ms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "measured_at": measured_at,
                "source": source,
            }
        )
        if performance_score is not UNSET:
            field_dict["performance_score"] = performance_score
        if lcp_ms is not UNSET:
            field_dict["lcp_ms"] = lcp_ms
        if cls_milli is not UNSET:
            field_dict["cls_milli"] = cls_milli
        if inp_ms is not UNSET:
            field_dict["inp_ms"] = inp_ms
        if ttfb_ms is not UNSET:
            field_dict["ttfb_ms"] = ttfb_ms

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        measured_at = datetime.datetime.fromisoformat(d.pop("measured_at"))

        source = UptimeVitalsPointSource(d.pop("source"))

        def _parse_performance_score(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        performance_score = _parse_performance_score(d.pop("performance_score", UNSET))

        def _parse_lcp_ms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        lcp_ms = _parse_lcp_ms(d.pop("lcp_ms", UNSET))

        def _parse_cls_milli(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cls_milli = _parse_cls_milli(d.pop("cls_milli", UNSET))

        def _parse_inp_ms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        inp_ms = _parse_inp_ms(d.pop("inp_ms", UNSET))

        def _parse_ttfb_ms(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        ttfb_ms = _parse_ttfb_ms(d.pop("ttfb_ms", UNSET))

        uptime_vitals_point = cls(
            measured_at=measured_at,
            source=source,
            performance_score=performance_score,
            lcp_ms=lcp_ms,
            cls_milli=cls_milli,
            inp_ms=inp_ms,
            ttfb_ms=ttfb_ms,
        )

        uptime_vitals_point.additional_properties = d
        return uptime_vitals_point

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
