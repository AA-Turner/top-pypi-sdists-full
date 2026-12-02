from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteVitalsAuditItem")


@_attrs_define
class SiteVitalsAuditItem:
    """One offending row inside an audit — a file, a third party, or a DOM element.

    This is what turns *"unused JavaScript, saves 1.2 s"* into *"`elementor-frontend.js` — 448 KB transferred, 712 KB of
    it never executed"*. Every numeric field is optional because Lighthouse's audits genuinely carry different columns
    (`details.headings` differs per audit); a client renders the ones that are present.

        Attributes:
            url (str): The resource's URL, truncated to 300 characters. Empty for an element row (`layout-shifts`) or an
                entity row (`third-parties-insight`). Example: https://acme.test/wp-content/plugins/revslider/js/rs6.min.js.
            label (str): A human-readable name — a DOM node's own label, a third party's name, a breakdown group. This is
                the half a **customer** recognises on their own page. Example: servenobid.com.
            selector (str): The CSS selector for an element row. Developer-facing, blank for a file row. Example: div.wp-
                block-group > figure.hero > img.attachment-card.
            resource_type (str): Lighthouse's own resource classification where the audit reported one. ⛔ Never guessed from
                the file extension.
            total_bytes (int | None): Bytes transferred for this resource.
            wasted_bytes (int | None): Bytes that would be saved by fixing this row.
            wasted_ms (int | None): Milliseconds this row cost, or would save. Depending on the audit this is a render-
                blocking delay, a script's CPU time, or a third party's main-thread time.
            score_milli (int | None): This row's own layout-shift contribution × 1000, for `layout-shifts`. Scaled by 1000
                for the same reason `cls_milli` is: an integer comparison can never land on the wrong side of a Core Web Vitals
                band boundary through float truncation.
    """

    url: str
    label: str
    selector: str
    resource_type: str
    total_bytes: int | None
    wasted_bytes: int | None
    wasted_ms: int | None
    score_milli: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        label = self.label

        selector = self.selector

        resource_type = self.resource_type

        total_bytes: int | None
        total_bytes = self.total_bytes

        wasted_bytes: int | None
        wasted_bytes = self.wasted_bytes

        wasted_ms: int | None
        wasted_ms = self.wasted_ms

        score_milli: int | None
        score_milli = self.score_milli

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "label": label,
                "selector": selector,
                "resource_type": resource_type,
                "total_bytes": total_bytes,
                "wasted_bytes": wasted_bytes,
                "wasted_ms": wasted_ms,
                "score_milli": score_milli,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        label = d.pop("label")

        selector = d.pop("selector")

        resource_type = d.pop("resource_type")

        def _parse_total_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        total_bytes = _parse_total_bytes(d.pop("total_bytes"))

        def _parse_wasted_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        wasted_bytes = _parse_wasted_bytes(d.pop("wasted_bytes"))

        def _parse_wasted_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        wasted_ms = _parse_wasted_ms(d.pop("wasted_ms"))

        def _parse_score_milli(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        score_milli = _parse_score_milli(d.pop("score_milli"))

        site_vitals_audit_item = cls(
            url=url,
            label=label,
            selector=selector,
            resource_type=resource_type,
            total_bytes=total_bytes,
            wasted_bytes=wasted_bytes,
            wasted_ms=wasted_ms,
            score_milli=score_milli,
        )

        site_vitals_audit_item.additional_properties = d
        return site_vitals_audit_item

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
