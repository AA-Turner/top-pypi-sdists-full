from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsFindingFigures")


@_attrs_define
class AdsFindingFigures:
    """The finding's numbers: e.g. `campaign`, `lost_budget_pct`, `lost_rank_pct`, `not_made` (ZA323-FU: why a change a
    person applied was not made, on the card that is open again: `class_off`, `stopped`, `learning` or `refused`),
    `impression_share_pct`, `clicks`, `extra_clicks` (a week, an estimate), `needed_micros`, `donor`, `move_micros`,
    `keywords`, `below_landing_page`, `below_ad_relevance`, `below_expected_ctr`, `fix`, `named_keywords`, `pages`; a
    dead campaign (`suggest_dead_campaign` / `dead_campaign`, za-218): `cost_micros`, `clicks`, `days`; paused-ad
    clutter (`suggest_paused_clutter` / `paused_clutter`, za-170): `campaign`, `ad_group`, `paused_ads`, `kept_ads`,
    `days`, `examples`; the month's run rate (`run_rate_warning`, za-220, from 90% of the ceiling): `projected_micros`,
    `ceiling_micros`, `share_pct`, `over`, `trim_campaigns` (the campaigns the trim cuts first, in its order), and the
    za-169 pacing verdict: `pacing` (`inside` | `trim` | `hold`), `trim_total_micros` (what the trim takes off the
    month), `landing_micros` (where the month then lands), `short_micros` (what no safe trim can cover) and
    `raises_held` (true when no budget is raised until the month fits); an intent cluster (`suggest_cluster_negative` /
    `cluster_negative`, za-223; `suggest_cluster_narrow` when the word alone would block a keyword or a converting
    search, and `cluster_negative_auto` when the audit blocked clear waste by itself, WASTEFIX docs/1006 §36.10a):
    `term` (the shared word), `match` (`PHRASE` for the word, `NARROW` for the searches themselves), `negatives` (the
    `[text, match]` pairs Apply adds), `covers` (the searches they block), `terms_count`, `examples`, `clicks`,
    `cost_micros`, `currency`; a search for a rival's brand (`suggest_brand_nav_elsewhere` / `brand_nav_elsewhere`:
    outside the competitor campaign, the brand as a PHRASE negative there; `suggest_brand_nav_bare` / `brand_nav_bare`:
    a bare or navigational brand search inside it, as an EXACT negative; za-114, docs/1006 §76): `brand`, `term`,
    `match`, `form` (`elsewhere`/`bare`), `terms_count`, `examples`, `clicks`, `cost_micros` (the 30-day spend the block
    frees); a free-host search Google credited with a conversion, which is not value (`suggest_free_seeker_negative` /
    `free_seeker_negative` / `free_seeker_pack_negative`, za-167): `term`, `match`, `conversions_milli`, `value_micros`,
    `clicks`, `cost_micros`, `vertical`, `pack_count`, `examples` (the first negatives of the vertical's free-seeker
    pack), `pack_of` on a pack row; a paused keyword that converted (`suggest_reenable_keyword` / `keyword_reenabled`,
    za-222): `keyword`, `conversions_milli`, `clicks`, `cost_micros`, `days`; a keyword that sells another product than
    its campaign (`wrong_product`, ADCOPY1): `keyword`, `ad_group`, `product`, `other_product`, `words`, `evidence`
    (keywords of the other product that carry the words); Apply pauses it. A keyword in several ad groups that serve one
    language and place (`duplicate_keyword`, DUPEKW1): `keyword`, `match_type`, `keeper` ("campaign > ad group" kept by
    its 30-day figures), `groups` (how many ad groups hold it), `copy_groups` (the copies Apply pauses), `twin_groups`
    (other match types, named, never paused); `duplicate_keyword_last` (the copy is its group's only active keyword:
    never paused, no Apply) and `duplicate_keyword_paused` (a copy paused, with its Undo) carry `keyword`, `ad_group`,
    `keeper`, `groups`. A copy is paused only when its campaign's places sit inside the keeper's (DUPEGEO1);
    `duplicate_keyword_overlap` (two campaigns whose places only overlap: nothing paused, no Apply — exclude the shared
    places from the broader campaign or keep it) carries `keyword`, `campaign`, `other_campaign`, `broader`, `overlap`
    (English place names) and `overlap_codes` (ISO country codes, empty unless every shared place is a country).
    BUDGETMV1 (za-186) on a budget-limited campaign: `options` (items are `AdsBudgetMoveOption`), `donor_reason`,
    `blocked` (`no_return`, `learning`, `owner`, `shared_budget`, `no_donor`, `too_small` or empty), `increase_micros`,
    `headroom_micros` (what the ceiling allows a day; null = no ceiling), `extra_clicks_day`, `extra_conversions_day`.

    """

    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ads_finding_figures = cls()

        ads_finding_figures.additional_properties = d
        return ads_finding_figures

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
