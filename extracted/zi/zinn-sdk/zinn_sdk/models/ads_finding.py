from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_finding_kind import AdsFindingKind
from ..models.ads_finding_status import AdsFindingStatus

if TYPE_CHECKING:
    from ..models.ads_finding_figures import AdsFindingFigures


T = TypeVar("T", bound="AdsFinding")


@_attrs_define
class AdsFinding:
    """FINDALL1 (za-211) — one thing the daily audit found on the account, in figures. Money is in micros of
    `figures.currency` (the ad account's).

        Attributes:
            id (UUID):
            connection_id (UUID):
            kind (AdsFindingKind):
            why (str): The reason in one code (`budget_limited`, `rank_limited`, `landing_below_average`,
                `suggest_asset_unlink`, …; the registry in `engine/engine/adsreport/registry.py` lists every one). SERVEWATCH:
                `serve_dropped`, `serve_never` (hourly: a campaign that stopped serving or never served, the change named, its
                revert waiting), and the daily `serve_rank_lost`, `bid_floor`, `tis_cap_low`, `tis_target_high`,
                `phrase_wrong_intent`, `results_zero`, `rebuild_drop`, `shared_negatives_missing`, `qs_systemic`,
                `bid_above_estimate`. Empty when the finding has no code of its own: the `kind` says it. za-212:
                `lp_seen_geo_block`, `lp_seen_cookie_wall`, `lp_seen_language` and `lp_seen_price` are the page as the searcher
                in a targeted market sees it, with `figures.named_markets` (`country/device/language`), `market_count`,
                `ad_price`, `page_price` and `wall_says`.
            detector (str): The detector that found it.
            status (AdsFindingStatus):
            suggested (bool): The change a step would have made with automatic changes on.
            can_apply (bool): The one click (`apply`) is offered.
            automatic (bool): An automatic change the audit made.
            figures (AdsFindingFigures): The finding's numbers: e.g. `campaign`, `lost_budget_pct`, `lost_rank_pct`,
                `not_made` (ZA323-FU: why a change a person applied was not made, on the card that is open again: `class_off`,
                `stopped`, `learning` or `refused`), `impression_share_pct`, `clicks`, `extra_clicks` (a week, an estimate),
                `needed_micros`, `donor`, `move_micros`, `keywords`, `below_landing_page`, `below_ad_relevance`,
                `below_expected_ctr`, `fix`, `named_keywords`, `pages`; a dead campaign (`suggest_dead_campaign` /
                `dead_campaign`, za-218): `cost_micros`, `clicks`, `days`; paused-ad clutter (`suggest_paused_clutter` /
                `paused_clutter`, za-170): `campaign`, `ad_group`, `paused_ads`, `kept_ads`, `days`, `examples`; the month's run
                rate (`run_rate_warning`, za-220, from 90% of the ceiling): `projected_micros`, `ceiling_micros`, `share_pct`,
                `over`, `trim_campaigns` (the campaigns the trim cuts first, in its order), and the za-169 pacing verdict:
                `pacing` (`inside` | `trim` | `hold`), `trim_total_micros` (what the trim takes off the month), `landing_micros`
                (where the month then lands), `short_micros` (what no safe trim can cover) and `raises_held` (true when no
                budget is raised until the month fits); an intent cluster (`suggest_cluster_negative` / `cluster_negative`,
                za-223; `suggest_cluster_narrow` when the word alone would block a keyword or a converting search, and
                `cluster_negative_auto` when the audit blocked clear waste by itself, WASTEFIX docs/1006 §36.10a): `term` (the
                shared word), `match` (`PHRASE` for the word, `NARROW` for the searches themselves), `negatives` (the `[text,
                match]` pairs Apply adds), `covers` (the searches they block), `terms_count`, `examples`, `clicks`,
                `cost_micros`, `currency`; a search for a rival's brand (`suggest_brand_nav_elsewhere` / `brand_nav_elsewhere`:
                outside the competitor campaign, the brand as a PHRASE negative there; `suggest_brand_nav_bare` /
                `brand_nav_bare`: a bare or navigational brand search inside it, as an EXACT negative; za-114, docs/1006 §76):
                `brand`, `term`, `match`, `form` (`elsewhere`/`bare`), `terms_count`, `examples`, `clicks`, `cost_micros` (the
                30-day spend the block frees); a free-host search Google credited with a conversion, which is not value
                (`suggest_free_seeker_negative` / `free_seeker_negative` / `free_seeker_pack_negative`, za-167): `term`,
                `match`, `conversions_milli`, `value_micros`, `clicks`, `cost_micros`, `vertical`, `pack_count`, `examples` (the
                first negatives of the vertical's free-seeker pack), `pack_of` on a pack row; a paused keyword that converted
                (`suggest_reenable_keyword` / `keyword_reenabled`, za-222): `keyword`, `conversions_milli`, `clicks`,
                `cost_micros`, `days`; a keyword that sells another product than its campaign (`wrong_product`, ADCOPY1):
                `keyword`, `ad_group`, `product`, `other_product`, `words`, `evidence` (keywords of the other product that carry
                the words); Apply pauses it. A keyword in several ad groups that serve one language and place
                (`duplicate_keyword`, DUPEKW1): `keyword`, `match_type`, `keeper` ("campaign > ad group" kept by its 30-day
                figures), `groups` (how many ad groups hold it), `copy_groups` (the copies Apply pauses), `twin_groups` (other
                match types, named, never paused); `duplicate_keyword_last` (the copy is its group's only active keyword: never
                paused, no Apply) and `duplicate_keyword_paused` (a copy paused, with its Undo) carry `keyword`, `ad_group`,
                `keeper`, `groups`. A copy is paused only when its campaign's places sit inside the keeper's (DUPEGEO1);
                `duplicate_keyword_overlap` (two campaigns whose places only overlap: nothing paused, no Apply — exclude the
                shared places from the broader campaign or keep it) carries `keyword`, `campaign`, `other_campaign`, `broader`,
                `overlap` (English place names) and `overlap_codes` (ISO country codes, empty unless every shared place is a
                country). BUDGETMV1 (za-186) on a budget-limited campaign: `options` (items are `AdsBudgetMoveOption`),
                `donor_reason`, `blocked` (`no_return`, `learning`, `owner`, `shared_budget`, `no_donor`, `too_small` or empty),
                `increase_micros`, `headroom_micros` (what the ceiling allows a day; null = no ceiling), `extra_clicks_day`,
                `extra_conversions_day`.
            change_id (None | UUID):
            first_seen_at (datetime.datetime):
            last_seen_at (datetime.datetime):
            closed_at (datetime.datetime | None):
    """

    id: UUID
    connection_id: UUID
    kind: AdsFindingKind
    why: str
    detector: str
    status: AdsFindingStatus
    suggested: bool
    can_apply: bool
    automatic: bool
    figures: AdsFindingFigures
    change_id: None | UUID
    first_seen_at: datetime.datetime
    last_seen_at: datetime.datetime
    closed_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        kind = self.kind.value

        why = self.why

        detector = self.detector

        status = self.status.value

        suggested = self.suggested

        can_apply = self.can_apply

        automatic = self.automatic

        figures = self.figures.to_dict()

        change_id: None | str
        if isinstance(self.change_id, UUID):
            change_id = str(self.change_id)
        else:
            change_id = self.change_id

        first_seen_at = self.first_seen_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        closed_at: None | str
        if isinstance(self.closed_at, datetime.datetime):
            closed_at = self.closed_at.isoformat()
        else:
            closed_at = self.closed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "kind": kind,
                "why": why,
                "detector": detector,
                "status": status,
                "suggested": suggested,
                "can_apply": can_apply,
                "automatic": automatic,
                "figures": figures,
                "change_id": change_id,
                "first_seen_at": first_seen_at,
                "last_seen_at": last_seen_at,
                "closed_at": closed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_finding_figures import AdsFindingFigures  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        kind = AdsFindingKind(d.pop("kind"))

        why = d.pop("why")

        detector = d.pop("detector")

        status = AdsFindingStatus(d.pop("status"))

        suggested = d.pop("suggested")

        can_apply = d.pop("can_apply")

        automatic = d.pop("automatic")

        figures = AdsFindingFigures.from_dict(d.pop("figures"))

        def _parse_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                change_id_type_0 = UUID(data)

                return change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        change_id = _parse_change_id(d.pop("change_id"))

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        def _parse_closed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                closed_at_type_0 = datetime.datetime.fromisoformat(data)

                return closed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        closed_at = _parse_closed_at(d.pop("closed_at"))

        ads_finding = cls(
            id=id,
            connection_id=connection_id,
            kind=kind,
            why=why,
            detector=detector,
            status=status,
            suggested=suggested,
            can_apply=can_apply,
            automatic=automatic,
            figures=figures,
            change_id=change_id,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
            closed_at=closed_at,
        )

        ads_finding.additional_properties = d
        return ads_finding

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
