from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_bid_ladder_row_next_step import AdsBidLadderRowNextStep
from ..models.ads_bid_ladder_row_platform import AdsBidLadderRowPlatform
from ..models.ads_bid_ladder_row_step import AdsBidLadderRowStep
from ..models.ads_bid_ladder_row_verdict import AdsBidLadderRowVerdict
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_bid_ladder_row_review_type_0 import AdsBidLadderRowReviewType0
    from ..models.ads_bid_ladder_row_serve_revert_type_0 import AdsBidLadderRowServeRevertType0
    from ..models.ads_smart_bid_health_item import AdsSmartBidHealthItem


T = TypeVar("T", bound="AdsBidLadderRow")


@_attrs_define
class AdsBidLadderRow:
    """One campaign on the bid-strategy ladder (za-183, docs/1006 §39).

    Attributes:
        campaign_id (str):
        campaign (str):
        platform (AdsBidLadderRowPlatform):
        channel (str): The network's campaign type (SEARCH, SHOPPING, DISPLAY, VIDEO, MULTI_CHANNEL, DEMAND_GEN,
            PERFORMANCE_MAX, …).
        step (AdsBidLadderRowStep): `impression_share` (Target Impression Share) is kept unless the campaign's objective
            asks for a share (za-184).
        next_step (AdsBidLadderRowNextStep):
        verdict (AdsBidLadderRowVerdict):
        need (int): Conversions the next step needs in window_days (vendor minimum x 1.5
        have (float):
        need_7d (int): Demand Gen: conversions also needed in the last 7 days (0: none).
        have_7d (float):
        window_days (int):
        vendor_min (int | None): The network's published minimum; null when it publishes none (the figure is ours).
        source (str): The vendor page the figure was read from.
        verified (str): The day the figure was read at the vendor.
        conversions (float):
        cost_micros (int):
        cpa_micros (int):
        roas (float):
        currency (str):
        frozen_until (datetime.datetime | None):
        switched_at (datetime.datetime | None):
        switched_from (None | str):
        switched_to (None | str):
        pending_change (None | str): The approved change carrying a switch the customer clicked.
        dismissed (bool):
        review (AdsBidLadderRowReviewType0 | None): The measured result 14 days after a switch, per day against the 30
            days before.
        focus (bool | Unset): za-258: the campaign bids for clicks while the account tracks conversions — its enabled
            primary conversion actions recorded at least `focus_floor` conversions in the last 30 days (ADSFOCUS-GUARD: the
            customer's own floor, else 15) — so it moves to Maximise conversions with no target whatever its own count, and
            is not stepped back to clicks for lacking one.
        focus_short (bool | Unset): ADSFOCUS-GUARD: the account recorded conversions, but fewer than `focus_floor`: the
            campaign stays on Maximise clicks (`account_conversions` of `focus_floor`).
        account_conversions (float | None | Unset): The account's 30-day conversions from enabled primary actions, when
            read for the focus (null: not read).
        focus_floor (int | Unset): The floor the focus was judged against (0: not judged).
        serve_revert (AdsBidLadderRowServeRevertType0 | None | Unset): ADSFOCUS-GUARD: the serving watch's verdict on
            the last switch — impressions fell more than half for 6 consecutive hours against the same hours before the
            switch, with under 60% of the day's budget spent. `outcome` `applied` = the old bidding was put back at once
            (our own switch); `queued` = putting it back waits for a person (a switch recorded before the guard, or a
            customer whose bids are approve-first); `refused:…` / `nothing_to_put_back` = told, not changed.
        no_switch_until (datetime.datetime | None | Unset): ADSFOCUS-GUARD: after the serving watch put a switch back,
            the ladder does not switch this campaign again before this time (14 days).
        sufficiency (bool | Unset): LADDERFIX: on a conversion strategy with fewer of its own primary conversions (30
            days) than the gate needs — `need`/`have`; proposed back to Maximise clicks with `gate_cap_micros` (approve-
            first).
        sufficiency_short (bool | Unset): LADDERFIX: ready by the ladder's rule but under the gate — it stays where it
            is (`have` of `need`).
        approve_first (bool | Unset): LADDERFIX: this proposal is never sent without a person's approval.
        gate_cap_micros (int | Unset): LADDERFIX: the max CPC limit the step back to Maximise clicks sets (0: no clicks
            to measure).
        valued_conversions (float | Unset): LADDERFIX: the 30-day primary conversions that carried a value.
        proposed_change (None | str | Unset): LADDERFIX: the pending change the ladder kept for approval.
        warm_start_until (None | str | Unset): za-264: no bid strategy change before this (an imported account's warm
            start).
        health_short (bool | Unset): za-329: ready to step up, but held until the conversion-health checks pass
            (`health`).
        health (list[AdsSmartBidHealthItem] | Unset): za-329: the checks holding the step up (empty when none).
    """

    campaign_id: str
    campaign: str
    platform: AdsBidLadderRowPlatform
    channel: str
    step: AdsBidLadderRowStep
    next_step: AdsBidLadderRowNextStep
    verdict: AdsBidLadderRowVerdict
    need: int
    have: float
    need_7d: int
    have_7d: float
    window_days: int
    vendor_min: int | None
    source: str
    verified: str
    conversions: float
    cost_micros: int
    cpa_micros: int
    roas: float
    currency: str
    frozen_until: datetime.datetime | None
    switched_at: datetime.datetime | None
    switched_from: None | str
    switched_to: None | str
    pending_change: None | str
    dismissed: bool
    review: AdsBidLadderRowReviewType0 | None
    focus: bool | Unset = UNSET
    focus_short: bool | Unset = UNSET
    account_conversions: float | None | Unset = UNSET
    focus_floor: int | Unset = UNSET
    serve_revert: AdsBidLadderRowServeRevertType0 | None | Unset = UNSET
    no_switch_until: datetime.datetime | None | Unset = UNSET
    sufficiency: bool | Unset = UNSET
    sufficiency_short: bool | Unset = UNSET
    approve_first: bool | Unset = UNSET
    gate_cap_micros: int | Unset = UNSET
    valued_conversions: float | Unset = UNSET
    proposed_change: None | str | Unset = UNSET
    warm_start_until: None | str | Unset = UNSET
    health_short: bool | Unset = UNSET
    health: list[AdsSmartBidHealthItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_bid_ladder_row_review_type_0 import AdsBidLadderRowReviewType0  # noqa: PLC0415
        from ..models.ads_bid_ladder_row_serve_revert_type_0 import AdsBidLadderRowServeRevertType0  # noqa: PLC0415

        campaign_id = self.campaign_id

        campaign = self.campaign

        platform = self.platform.value

        channel = self.channel

        step = self.step.value

        next_step = self.next_step.value

        verdict = self.verdict.value

        need = self.need

        have = self.have

        need_7d = self.need_7d

        have_7d = self.have_7d

        window_days = self.window_days

        vendor_min: int | None
        vendor_min = self.vendor_min

        source = self.source

        verified = self.verified

        conversions = self.conversions

        cost_micros = self.cost_micros

        cpa_micros = self.cpa_micros

        roas = self.roas

        currency = self.currency

        frozen_until: None | str
        if isinstance(self.frozen_until, datetime.datetime):
            frozen_until = self.frozen_until.isoformat()
        else:
            frozen_until = self.frozen_until

        switched_at: None | str
        if isinstance(self.switched_at, datetime.datetime):
            switched_at = self.switched_at.isoformat()
        else:
            switched_at = self.switched_at

        switched_from: None | str
        switched_from = self.switched_from

        switched_to: None | str
        switched_to = self.switched_to

        pending_change: None | str
        pending_change = self.pending_change

        dismissed = self.dismissed

        review: dict[str, Any] | None
        if isinstance(self.review, AdsBidLadderRowReviewType0):
            review = self.review.to_dict()
        else:
            review = self.review

        focus = self.focus

        focus_short = self.focus_short

        account_conversions: float | None | Unset
        if isinstance(self.account_conversions, Unset):
            account_conversions = UNSET
        else:
            account_conversions = self.account_conversions

        focus_floor = self.focus_floor

        serve_revert: dict[str, Any] | None | Unset
        if isinstance(self.serve_revert, Unset):
            serve_revert = UNSET
        elif isinstance(self.serve_revert, AdsBidLadderRowServeRevertType0):
            serve_revert = self.serve_revert.to_dict()
        else:
            serve_revert = self.serve_revert

        no_switch_until: None | str | Unset
        if isinstance(self.no_switch_until, Unset):
            no_switch_until = UNSET
        elif isinstance(self.no_switch_until, datetime.datetime):
            no_switch_until = self.no_switch_until.isoformat()
        else:
            no_switch_until = self.no_switch_until

        sufficiency = self.sufficiency

        sufficiency_short = self.sufficiency_short

        approve_first = self.approve_first

        gate_cap_micros = self.gate_cap_micros

        valued_conversions = self.valued_conversions

        proposed_change: None | str | Unset
        if isinstance(self.proposed_change, Unset):
            proposed_change = UNSET
        else:
            proposed_change = self.proposed_change

        warm_start_until: None | str | Unset
        if isinstance(self.warm_start_until, Unset):
            warm_start_until = UNSET
        else:
            warm_start_until = self.warm_start_until

        health_short = self.health_short

        health: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.health, Unset):
            health = []
            for health_item_data in self.health:
                health_item = health_item_data.to_dict()
                health.append(health_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "campaign": campaign,
                "platform": platform,
                "channel": channel,
                "step": step,
                "next_step": next_step,
                "verdict": verdict,
                "need": need,
                "have": have,
                "need_7d": need_7d,
                "have_7d": have_7d,
                "window_days": window_days,
                "vendor_min": vendor_min,
                "source": source,
                "verified": verified,
                "conversions": conversions,
                "cost_micros": cost_micros,
                "cpa_micros": cpa_micros,
                "roas": roas,
                "currency": currency,
                "frozen_until": frozen_until,
                "switched_at": switched_at,
                "switched_from": switched_from,
                "switched_to": switched_to,
                "pending_change": pending_change,
                "dismissed": dismissed,
                "review": review,
            }
        )
        if focus is not UNSET:
            field_dict["focus"] = focus
        if focus_short is not UNSET:
            field_dict["focus_short"] = focus_short
        if account_conversions is not UNSET:
            field_dict["account_conversions"] = account_conversions
        if focus_floor is not UNSET:
            field_dict["focus_floor"] = focus_floor
        if serve_revert is not UNSET:
            field_dict["serve_revert"] = serve_revert
        if no_switch_until is not UNSET:
            field_dict["no_switch_until"] = no_switch_until
        if sufficiency is not UNSET:
            field_dict["sufficiency"] = sufficiency
        if sufficiency_short is not UNSET:
            field_dict["sufficiency_short"] = sufficiency_short
        if approve_first is not UNSET:
            field_dict["approve_first"] = approve_first
        if gate_cap_micros is not UNSET:
            field_dict["gate_cap_micros"] = gate_cap_micros
        if valued_conversions is not UNSET:
            field_dict["valued_conversions"] = valued_conversions
        if proposed_change is not UNSET:
            field_dict["proposed_change"] = proposed_change
        if warm_start_until is not UNSET:
            field_dict["warm_start_until"] = warm_start_until
        if health_short is not UNSET:
            field_dict["health_short"] = health_short
        if health is not UNSET:
            field_dict["health"] = health

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_bid_ladder_row_review_type_0 import AdsBidLadderRowReviewType0  # noqa: PLC0415
        from ..models.ads_bid_ladder_row_serve_revert_type_0 import AdsBidLadderRowServeRevertType0  # noqa: PLC0415
        from ..models.ads_smart_bid_health_item import AdsSmartBidHealthItem  # noqa: PLC0415

        d = dict(src_dict)
        campaign_id = d.pop("campaign_id")

        campaign = d.pop("campaign")

        platform = AdsBidLadderRowPlatform(d.pop("platform"))

        channel = d.pop("channel")

        step = AdsBidLadderRowStep(d.pop("step"))

        next_step = AdsBidLadderRowNextStep(d.pop("next_step"))

        verdict = AdsBidLadderRowVerdict(d.pop("verdict"))

        need = d.pop("need")

        have = d.pop("have")

        need_7d = d.pop("need_7d")

        have_7d = d.pop("have_7d")

        window_days = d.pop("window_days")

        def _parse_vendor_min(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        vendor_min = _parse_vendor_min(d.pop("vendor_min"))

        source = d.pop("source")

        verified = d.pop("verified")

        conversions = d.pop("conversions")

        cost_micros = d.pop("cost_micros")

        cpa_micros = d.pop("cpa_micros")

        roas = d.pop("roas")

        currency = d.pop("currency")

        def _parse_frozen_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                frozen_until_type_0 = datetime.datetime.fromisoformat(data)

                return frozen_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        frozen_until = _parse_frozen_until(d.pop("frozen_until"))

        def _parse_switched_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                switched_at_type_0 = datetime.datetime.fromisoformat(data)

                return switched_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        switched_at = _parse_switched_at(d.pop("switched_at"))

        def _parse_switched_from(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        switched_from = _parse_switched_from(d.pop("switched_from"))

        def _parse_switched_to(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        switched_to = _parse_switched_to(d.pop("switched_to"))

        def _parse_pending_change(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        pending_change = _parse_pending_change(d.pop("pending_change"))

        dismissed = d.pop("dismissed")

        def _parse_review(data: object) -> AdsBidLadderRowReviewType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                review_type_0 = AdsBidLadderRowReviewType0.from_dict(data)

                return review_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsBidLadderRowReviewType0 | None, data)

        review = _parse_review(d.pop("review"))

        focus = d.pop("focus", UNSET)

        focus_short = d.pop("focus_short", UNSET)

        def _parse_account_conversions(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        account_conversions = _parse_account_conversions(d.pop("account_conversions", UNSET))

        focus_floor = d.pop("focus_floor", UNSET)

        def _parse_serve_revert(data: object) -> AdsBidLadderRowServeRevertType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                serve_revert_type_0 = AdsBidLadderRowServeRevertType0.from_dict(data)

                return serve_revert_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsBidLadderRowServeRevertType0 | None | Unset, data)

        serve_revert = _parse_serve_revert(d.pop("serve_revert", UNSET))

        def _parse_no_switch_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                no_switch_until_type_0 = datetime.datetime.fromisoformat(data)

                return no_switch_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        no_switch_until = _parse_no_switch_until(d.pop("no_switch_until", UNSET))

        sufficiency = d.pop("sufficiency", UNSET)

        sufficiency_short = d.pop("sufficiency_short", UNSET)

        approve_first = d.pop("approve_first", UNSET)

        gate_cap_micros = d.pop("gate_cap_micros", UNSET)

        valued_conversions = d.pop("valued_conversions", UNSET)

        def _parse_proposed_change(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        proposed_change = _parse_proposed_change(d.pop("proposed_change", UNSET))

        def _parse_warm_start_until(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        warm_start_until = _parse_warm_start_until(d.pop("warm_start_until", UNSET))

        health_short = d.pop("health_short", UNSET)

        _health = d.pop("health", UNSET)
        health: list[AdsSmartBidHealthItem] | Unset = UNSET
        if _health is not UNSET:
            health = []
            for health_item_data in _health:
                health_item = AdsSmartBidHealthItem.from_dict(health_item_data)

                health.append(health_item)

        ads_bid_ladder_row = cls(
            campaign_id=campaign_id,
            campaign=campaign,
            platform=platform,
            channel=channel,
            step=step,
            next_step=next_step,
            verdict=verdict,
            need=need,
            have=have,
            need_7d=need_7d,
            have_7d=have_7d,
            window_days=window_days,
            vendor_min=vendor_min,
            source=source,
            verified=verified,
            conversions=conversions,
            cost_micros=cost_micros,
            cpa_micros=cpa_micros,
            roas=roas,
            currency=currency,
            frozen_until=frozen_until,
            switched_at=switched_at,
            switched_from=switched_from,
            switched_to=switched_to,
            pending_change=pending_change,
            dismissed=dismissed,
            review=review,
            focus=focus,
            focus_short=focus_short,
            account_conversions=account_conversions,
            focus_floor=focus_floor,
            serve_revert=serve_revert,
            no_switch_until=no_switch_until,
            sufficiency=sufficiency,
            sufficiency_short=sufficiency_short,
            approve_first=approve_first,
            gate_cap_micros=gate_cap_micros,
            valued_conversions=valued_conversions,
            proposed_change=proposed_change,
            warm_start_until=warm_start_until,
            health_short=health_short,
            health=health,
        )

        ads_bid_ladder_row.additional_properties = d
        return ads_bid_ladder_row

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
