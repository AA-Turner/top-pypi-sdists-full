from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_vitals_history_point_source import SiteVitalsHistoryPointSource
from ..models.vitals_band import VitalsBand

T = TypeVar("T", bound="SiteVitalsHistoryPoint")


@_attrs_define
class SiteVitalsHistoryPoint:
    """One measurement on a site's speed trend line (docs/85 §4.1).

    Attributes:
        measured_at (datetime.datetime):
        source (SiteVitalsHistoryPointSource): Clients MUST key on this. A `field` (CrUX) reading and a `lab`
            (Lighthouse) reading are different measurements, and drawing them as one series is how a site appears to
            "improve 30 points overnight" by having crossed CrUX's traffic threshold.
        performance_score (int | None):
        accessibility_score (int | None):
        best_practices_score (int | None):
        seo_score (int | None):
        lcp_ms (int | None):
        cls_milli (int | None):
        inp_ms (int | None):
        band (VitalsBand): A Core Web Vitals verdict against Google's published p75 thresholds.

            The overall `band` is the **worst** of the three measured metrics, because that is how Google assesses a page:
            an origin passes only when all three are good. Unmeasured metrics are skipped rather than counted as failures —
            INP is routinely absent from a lab run on a page with no interactions, and treating that as `poor` would mark
            most static sites as failing.

            `unknown` means nobody has measured, and must never be rendered as `good`.
        score_delta (int | None): Change in `performance_score` against the previous point **of the same source** — the
            "did it go up or down" the customer actually asks.

            `null`, never `0`, when either side is unmeasured. A zero delta is the real claim "it did not move"; a site
            whose earlier run failed has not "not moved", it has not been compared. Computed server-side so two clients
            cannot subtract two nullable columns two different ways.
    """

    measured_at: datetime.datetime
    source: SiteVitalsHistoryPointSource
    performance_score: int | None
    accessibility_score: int | None
    best_practices_score: int | None
    seo_score: int | None
    lcp_ms: int | None
    cls_milli: int | None
    inp_ms: int | None
    band: VitalsBand
    score_delta: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        measured_at = self.measured_at.isoformat()

        source = self.source.value

        performance_score: int | None
        performance_score = self.performance_score

        accessibility_score: int | None
        accessibility_score = self.accessibility_score

        best_practices_score: int | None
        best_practices_score = self.best_practices_score

        seo_score: int | None
        seo_score = self.seo_score

        lcp_ms: int | None
        lcp_ms = self.lcp_ms

        cls_milli: int | None
        cls_milli = self.cls_milli

        inp_ms: int | None
        inp_ms = self.inp_ms

        band = self.band.value

        score_delta: int | None
        score_delta = self.score_delta

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "measured_at": measured_at,
                "source": source,
                "performance_score": performance_score,
                "accessibility_score": accessibility_score,
                "best_practices_score": best_practices_score,
                "seo_score": seo_score,
                "lcp_ms": lcp_ms,
                "cls_milli": cls_milli,
                "inp_ms": inp_ms,
                "band": band,
                "score_delta": score_delta,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        measured_at = datetime.datetime.fromisoformat(d.pop("measured_at"))

        source = SiteVitalsHistoryPointSource(d.pop("source"))

        def _parse_performance_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        performance_score = _parse_performance_score(d.pop("performance_score"))

        def _parse_accessibility_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        accessibility_score = _parse_accessibility_score(d.pop("accessibility_score"))

        def _parse_best_practices_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        best_practices_score = _parse_best_practices_score(d.pop("best_practices_score"))

        def _parse_seo_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        seo_score = _parse_seo_score(d.pop("seo_score"))

        def _parse_lcp_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        lcp_ms = _parse_lcp_ms(d.pop("lcp_ms"))

        def _parse_cls_milli(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cls_milli = _parse_cls_milli(d.pop("cls_milli"))

        def _parse_inp_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        inp_ms = _parse_inp_ms(d.pop("inp_ms"))

        band = VitalsBand(d.pop("band"))

        def _parse_score_delta(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        score_delta = _parse_score_delta(d.pop("score_delta"))

        site_vitals_history_point = cls(
            measured_at=measured_at,
            source=source,
            performance_score=performance_score,
            accessibility_score=accessibility_score,
            best_practices_score=best_practices_score,
            seo_score=seo_score,
            lcp_ms=lcp_ms,
            cls_milli=cls_milli,
            inp_ms=inp_ms,
            band=band,
            score_delta=score_delta,
        )

        site_vitals_history_point.additional_properties = d
        return site_vitals_history_point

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
