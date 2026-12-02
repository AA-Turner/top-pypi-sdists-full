from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_vitals_opportunity_group import SiteVitalsOpportunityGroup
from ..models.site_vitals_opportunity_owner import SiteVitalsOpportunityOwner

if TYPE_CHECKING:
    from ..models.site_vitals_audit_item import SiteVitalsAuditItem


T = TypeVar("T", bound="SiteVitalsOpportunity")


@_attrs_define
class SiteVitalsOpportunity:
    """One audit's finding about a page, as Lighthouse reported it.

    ⚠️ **The name is narrower than the thing.** This carries diagnostics and passed audits as well as quantified
    opportunities — see `group`. It was not renamed because the name is the join key an optimisation tier is scoped
    against (docs/61 §4.5) and is already in the SDK, the CLI and the admin console; `group` carries the distinction
    instead, and every consumer reads it.

    A saving that Lighthouse did not quantify is `null`, never `0`: a zero asserts "fixing this would gain you nothing",
    which is a much stronger claim than "this was not measured".

        Attributes:
            audit_id (str): Lighthouse's stable audit identifier (`render-blocking-insight`, `unused-javascript`, `layout-
                shifts`, `lcp-discovery-insight`, …).

                Exposed alongside the human title because it is the **join key** an optimisation tier is scoped against:
                Lighthouse rewords titles between releases, but the ids are the contract.

                ⚠️ Lighthouse **13 renamed most of them**: the classic opportunity audits (`render-blocking-resources`, `modern-
                image-formats`, `third-party-summary`, …) were replaced by *insights*. Clients must treat an unrecognised id as
                ordinary and render the audit from its numbers rather than from a hardcoded id list. Example: render-blocking-
                insight.
            title (str): Lighthouse's own wording, passed through unchanged so this dashboard and a customer's own PageSpeed
                run do not disagree about what the problem is called. Example: Render-blocking requests.
            savings_ms (int | None): Estimated load time saved by fixing it. Null when not quantified.
            savings_bytes (int | None): Estimated bytes saved by fixing it. Null when not quantified.
            owner (SiteVitalsOpportunityOwner): Who has to fix it (docs/85 §3).

                `site` — the customer's content, theme or plugins. `platform` — **our** server configuration: `server-response-
                time` is TTFB on a box we run, and telling a customer to "improve server response times" on hosting they pay us
                for is our defect presented as their homework.

                On a **customer** surface this is always `site`: the engine filters platform-owned audits out before
                serialization, and they are never counted toward a speed-up recommendation. Staff surfaces return both, because
                a regression in our own TTFB is a real finding an operator can act on.
            item_count (int): How many resources the audit flagged in total. `0` when the audit carried no item list, which
                is normal for page-weight style audits.

                Deliberately **not** `items.length`: `items` is capped at 8, so reporting its length as the count would say "8
                files" about a page with thirty-three — which is what `third-parties-insight` reports on a real news site.
            group (SiteVitalsOpportunityGroup): Which of PageSpeed's three sections this audit belongs in.

                `opportunity` — quantified and actionable. `diagnostic` — a fact that explains a metric but carries no price
                (*"your LCP element is this image"*, *"these elements shifted"*). `passed` — Lighthouse scored it 100.

                ⛔ Clients must **not** infer this from `savings_ms` being null: several diagnostics are unquantifiable by
                nature, and several passed audits report a saving of exactly 0. Only `opportunity` rows are counted toward a
                speed-up recommendation.
            score (int | None): Lighthouse's 0-100 score for this individual audit. Null means informative or not-
                applicable, which is **not** zero.
            display_value (str): Lighthouse's own summary line (*"Total size was 3,398 KiB"*).

                ⚠️ **Vendor English.** It is on the wire for staff surfaces and for a customer comparing against PageSpeed
                themselves; a localized surface must render `numeric_value`/`numeric_unit` instead (CLAUDE.md §2.19). Example:
                Est savings of 780 ms.
            numeric_value (int | None): The audit's headline figure — the translatable equivalent of `display_value`.

                ⛔ Not derivable from `items`: `total-byte-weight` lists the ten heaviest resources and only eight are returned,
                so summing the rows under-reports the page weight the audit exists to state. Example: 3479552.
            numeric_unit (str): Lighthouse's unit for `numeric_value` — `byte`, `millisecond`, `element`. Example: byte.
            items (list[SiteVitalsAuditItem]): The offending rows themselves, worst first — the files, third parties or DOM
                elements the audit flagged, each with its size and its cost.

                Bounded at 8 because `third-parties-insight` on a real news site reports 33 rows and `bootup-time` 27; storing
                every one per sample per site is how a measurement table becomes the largest table in the database. `item_count`
                carries the true total alongside, so "8 of 33" is never mistaken for "8".
    """

    audit_id: str
    title: str
    savings_ms: int | None
    savings_bytes: int | None
    owner: SiteVitalsOpportunityOwner
    item_count: int
    group: SiteVitalsOpportunityGroup
    score: int | None
    display_value: str
    numeric_value: int | None
    numeric_unit: str
    items: list[SiteVitalsAuditItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        audit_id = self.audit_id

        title = self.title

        savings_ms: int | None
        savings_ms = self.savings_ms

        savings_bytes: int | None
        savings_bytes = self.savings_bytes

        owner = self.owner.value

        item_count = self.item_count

        group = self.group.value

        score: int | None
        score = self.score

        display_value = self.display_value

        numeric_value: int | None
        numeric_value = self.numeric_value

        numeric_unit = self.numeric_unit

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "audit_id": audit_id,
                "title": title,
                "savings_ms": savings_ms,
                "savings_bytes": savings_bytes,
                "owner": owner,
                "item_count": item_count,
                "group": group,
                "score": score,
                "display_value": display_value,
                "numeric_value": numeric_value,
                "numeric_unit": numeric_unit,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_vitals_audit_item import SiteVitalsAuditItem  # noqa: PLC0415

        d = dict(src_dict)
        audit_id = d.pop("audit_id")

        title = d.pop("title")

        def _parse_savings_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        savings_ms = _parse_savings_ms(d.pop("savings_ms"))

        def _parse_savings_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        savings_bytes = _parse_savings_bytes(d.pop("savings_bytes"))

        owner = SiteVitalsOpportunityOwner(d.pop("owner"))

        item_count = d.pop("item_count")

        group = SiteVitalsOpportunityGroup(d.pop("group"))

        def _parse_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        score = _parse_score(d.pop("score"))

        display_value = d.pop("display_value")

        def _parse_numeric_value(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        numeric_value = _parse_numeric_value(d.pop("numeric_value"))

        numeric_unit = d.pop("numeric_unit")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SiteVitalsAuditItem.from_dict(items_item_data)

            items.append(items_item)

        site_vitals_opportunity = cls(
            audit_id=audit_id,
            title=title,
            savings_ms=savings_ms,
            savings_bytes=savings_bytes,
            owner=owner,
            item_count=item_count,
            group=group,
            score=score,
            display_value=display_value,
            numeric_value=numeric_value,
            numeric_unit=numeric_unit,
            items=items,
        )

        site_vitals_opportunity.additional_properties = d
        return site_vitals_opportunity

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
