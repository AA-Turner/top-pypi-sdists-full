from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_vitals_not_measurable_reason import SiteVitalsNotMeasurableReason
from ..models.site_vitals_source import SiteVitalsSource
from ..models.vitals_band import VitalsBand

if TYPE_CHECKING:
    from ..models.site_vitals_opportunity import SiteVitalsOpportunity
    from ..models.site_vitals_screenshots import SiteVitalsScreenshots


T = TypeVar("T", bound="SiteVitals")


@_attrs_define
class SiteVitals:
    """One site's newest homepage Core Web Vitals reading. See `getSiteVitals` for why `source` must be rendered and why
    collection is asynchronous.

    Metrics are `null` and bands are `unknown` when unmeasured — never `0` and never `good`. `unknown` is a first-class
    value: a site nobody has measured must render differently from a site measured and found good.

        Attributes:
            available (bool): Whether any vitals reading exists for this site yet.
            url (str): The exact URL measured. Empty when unavailable.
            source (SiteVitalsSource): `field` = Chrome UX Report (real users, what Google ranks on); `lab` = a synthetic
                Lighthouse run. Clients MUST label which is shown.

                Empty string when unavailable, following `php_version` — an absent *category* is spelled as the empty string in
                this spec, not as `null`.
            field_available (bool): Whether real-user (field) data exists for this site at all, independent of which reading
                is returned — so the UI can say "no real-user data yet" while still showing the lab number.
            lcp_ms (int | None): Largest Contentful Paint, p75, milliseconds. Good ≤ 2500, poor > 4000.
            cls_milli (int | None): Cumulative Layout Shift, p75, in **thousandths** (0.083 → `83`). An integer so no band
                comparison is ever made against a float at the 0.1/0.25 boundaries; clients render `cls_milli / 1000`. Good ≤
                100, poor > 250.
            inp_ms (int | None): Interaction to Next Paint, p75, milliseconds. Good ≤ 200, poor > 500. INP replaced First
                Input Delay as a Core Web Vital in March 2024; FID is retired and is deliberately not reported.
            ttfb_ms (int | None): Time to First Byte — a diagnostic, not a Core Web Vital.
            fcp_ms (int | None): First Contentful Paint — a diagnostic, not a Core Web Vital.
            performance_score (int | None): Lighthouse performance score, 0–100. Always `null` on a `field` reading — the
                Chrome UX Report computes no score, and inventing one would present a number Google never produced.
            accessibility_score (int | None): Lighthouse accessibility score, 0–100. Lighthouse computes all four of its
                categories from a **single** page load, so this costs about a second on a 10–30 s run — before W11F it was
                computed and discarded.

                `null` on a `field` reading, and on any `lab` reading taken before this shipped. Never `0` for "not measured": 0
                is a real and very bad score.
            best_practices_score (int | None): Lighthouse best-practices score, 0–100 — mixed content, deprecated APIs,
                console errors. `null` on a `field` reading.
            seo_score (int | None): Lighthouse SEO score, 0–100. `null` on a `field` reading.
            stack_packs (list[str]): The technology stacks Lighthouse detected on this run (`wordpress`, `woocommerce`, …).

                **Ids only.** Lighthouse also ships stack-specific remediation *text*; that is untranslated vendor English and
                never reaches a customer surface. The value here is the **detection**, which is the only thing in the system
                that knows what a `one_click` site actually runs.
            band (VitalsBand): A Core Web Vitals verdict against Google's published p75 thresholds.

                The overall `band` is the **worst** of the three measured metrics, because that is how Google assesses a page:
                an origin passes only when all three are good. Unmeasured metrics are skipped rather than counted as failures —
                INP is routinely absent from a lab run on a page with no interactions, and treating that as `poor` would mark
                most static sites as failing.

                `unknown` means nobody has measured, and must never be rendered as `good`.
            lcp_band (VitalsBand): A Core Web Vitals verdict against Google's published p75 thresholds.

                The overall `band` is the **worst** of the three measured metrics, because that is how Google assesses a page:
                an origin passes only when all three are good. Unmeasured metrics are skipped rather than counted as failures —
                INP is routinely absent from a lab run on a page with no interactions, and treating that as `poor` would mark
                most static sites as failing.

                `unknown` means nobody has measured, and must never be rendered as `good`.
            cls_band (VitalsBand): A Core Web Vitals verdict against Google's published p75 thresholds.

                The overall `band` is the **worst** of the three measured metrics, because that is how Google assesses a page:
                an origin passes only when all three are good. Unmeasured metrics are skipped rather than counted as failures —
                INP is routinely absent from a lab run on a page with no interactions, and treating that as `poor` would mark
                most static sites as failing.

                `unknown` means nobody has measured, and must never be rendered as `good`.
            inp_band (VitalsBand): A Core Web Vitals verdict against Google's published p75 thresholds.

                The overall `band` is the **worst** of the three measured metrics, because that is how Google assesses a page:
                an origin passes only when all three are good. Unmeasured metrics are skipped rather than counted as failures —
                INP is routinely absent from a lab run on a page with no interactions, and treating that as `poor` would mark
                most static sites as failing.

                `unknown` means nobody has measured, and must never be rendered as `good`.
            measured_at (datetime.datetime | None):
            opportunities (list[SiteVitalsOpportunity]): What is actually making this page slow, **largest saving first** —
                the "why" behind the numbers above.

                ⚠️ An empty array does **not** mean "nothing to fix". It means this reading carries no opportunities, which is
                always the case for a `field` reading: the Chrome UX Report describes what real users experienced, not what the
                page could do differently. Rendering empty as "your site is perfect" would be a false all-clear on exactly the
                sites we know least about.

                Always describes the same measurement as the metrics above — these come from the reading being returned, never
                merged across runs.
            screenshots (SiteVitalsScreenshots): What the page looked like while it loaded — the filmstrip and the finished
                render.

                `available` is reported separately from the parent envelope's flag because a perfectly good measurement can
                carry no pictures: a `field` (CrUX) reading photographs nothing, and a `lab` reading taken while the platform's
                object storage was unconfigured stored nothing. An empty `frames` list on its own would make "we did not keep
                the pictures" look identical to "the page rendered nothing".
            not_measurable_reason (SiteVitalsNotMeasurableReason): Why the newest scheduled run could not measure the
                homepage at all, or `""`. `not_html`: the homepage is not served as a web page (for example plain text);
                `not_found`: the homepage answers 404/410; `no_dns`: the site's name does not resolve. This is the SITE's state,
                which its owner can fix, never a platform error: render it plainly. Such a site is re-tried about once a day.
                Set alongside an older reading too (`available` stays `true`): that reading is then not being refreshed. Always
                `""` on an on-demand check's `result`.
            not_measurable_at (datetime.datetime | None): When the run that found the site not measurable happened; `null`
                with an empty reason.
    """

    available: bool
    url: str
    source: SiteVitalsSource
    field_available: bool
    lcp_ms: int | None
    cls_milli: int | None
    inp_ms: int | None
    ttfb_ms: int | None
    fcp_ms: int | None
    performance_score: int | None
    accessibility_score: int | None
    best_practices_score: int | None
    seo_score: int | None
    stack_packs: list[str]
    band: VitalsBand
    lcp_band: VitalsBand
    cls_band: VitalsBand
    inp_band: VitalsBand
    measured_at: datetime.datetime | None
    opportunities: list[SiteVitalsOpportunity]
    screenshots: SiteVitalsScreenshots
    not_measurable_reason: SiteVitalsNotMeasurableReason
    not_measurable_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        url = self.url

        source = self.source.value

        field_available = self.field_available

        lcp_ms: int | None
        lcp_ms = self.lcp_ms

        cls_milli: int | None
        cls_milli = self.cls_milli

        inp_ms: int | None
        inp_ms = self.inp_ms

        ttfb_ms: int | None
        ttfb_ms = self.ttfb_ms

        fcp_ms: int | None
        fcp_ms = self.fcp_ms

        performance_score: int | None
        performance_score = self.performance_score

        accessibility_score: int | None
        accessibility_score = self.accessibility_score

        best_practices_score: int | None
        best_practices_score = self.best_practices_score

        seo_score: int | None
        seo_score = self.seo_score

        stack_packs = self.stack_packs

        band = self.band.value

        lcp_band = self.lcp_band.value

        cls_band = self.cls_band.value

        inp_band = self.inp_band.value

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        opportunities = []
        for opportunities_item_data in self.opportunities:
            opportunities_item = opportunities_item_data.to_dict()
            opportunities.append(opportunities_item)

        screenshots = self.screenshots.to_dict()

        not_measurable_reason = self.not_measurable_reason.value

        not_measurable_at: None | str
        if isinstance(self.not_measurable_at, datetime.datetime):
            not_measurable_at = self.not_measurable_at.isoformat()
        else:
            not_measurable_at = self.not_measurable_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "url": url,
                "source": source,
                "field_available": field_available,
                "lcp_ms": lcp_ms,
                "cls_milli": cls_milli,
                "inp_ms": inp_ms,
                "ttfb_ms": ttfb_ms,
                "fcp_ms": fcp_ms,
                "performance_score": performance_score,
                "accessibility_score": accessibility_score,
                "best_practices_score": best_practices_score,
                "seo_score": seo_score,
                "stack_packs": stack_packs,
                "band": band,
                "lcp_band": lcp_band,
                "cls_band": cls_band,
                "inp_band": inp_band,
                "measured_at": measured_at,
                "opportunities": opportunities,
                "screenshots": screenshots,
                "not_measurable_reason": not_measurable_reason,
                "not_measurable_at": not_measurable_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_vitals_opportunity import SiteVitalsOpportunity  # noqa: PLC0415
        from ..models.site_vitals_screenshots import SiteVitalsScreenshots  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        url = d.pop("url")

        source = SiteVitalsSource(d.pop("source"))

        field_available = d.pop("field_available")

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

        def _parse_ttfb_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ttfb_ms = _parse_ttfb_ms(d.pop("ttfb_ms"))

        def _parse_fcp_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        fcp_ms = _parse_fcp_ms(d.pop("fcp_ms"))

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

        stack_packs = cast(list[str], d.pop("stack_packs"))

        band = VitalsBand(d.pop("band"))

        lcp_band = VitalsBand(d.pop("lcp_band"))

        cls_band = VitalsBand(d.pop("cls_band"))

        inp_band = VitalsBand(d.pop("inp_band"))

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

        opportunities = []
        _opportunities = d.pop("opportunities")
        for opportunities_item_data in _opportunities:
            opportunities_item = SiteVitalsOpportunity.from_dict(opportunities_item_data)

            opportunities.append(opportunities_item)

        screenshots = SiteVitalsScreenshots.from_dict(d.pop("screenshots"))

        not_measurable_reason = SiteVitalsNotMeasurableReason(d.pop("not_measurable_reason"))

        def _parse_not_measurable_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                not_measurable_at_type_0 = datetime.datetime.fromisoformat(data)

                return not_measurable_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        not_measurable_at = _parse_not_measurable_at(d.pop("not_measurable_at"))

        site_vitals = cls(
            available=available,
            url=url,
            source=source,
            field_available=field_available,
            lcp_ms=lcp_ms,
            cls_milli=cls_milli,
            inp_ms=inp_ms,
            ttfb_ms=ttfb_ms,
            fcp_ms=fcp_ms,
            performance_score=performance_score,
            accessibility_score=accessibility_score,
            best_practices_score=best_practices_score,
            seo_score=seo_score,
            stack_packs=stack_packs,
            band=band,
            lcp_band=lcp_band,
            cls_band=cls_band,
            inp_band=inp_band,
            measured_at=measured_at,
            opportunities=opportunities,
            screenshots=screenshots,
            not_measurable_reason=not_measurable_reason,
            not_measurable_at=not_measurable_at,
        )

        site_vitals.additional_properties = d
        return site_vitals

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
