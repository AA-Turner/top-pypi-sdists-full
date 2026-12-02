from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_change_proposed_by_kind_type_1 import AdsChangeProposedByKindType1
from ..models.ads_change_proposed_by_kind_type_2_type_1 import AdsChangeProposedByKindType2Type1
from ..models.ads_change_proposed_by_kind_type_3_type_1 import AdsChangeProposedByKindType3Type1
from ..models.ads_change_status import AdsChangeStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_change_summary import AdsChangeSummary


T = TypeVar("T", bound="AdsChange")


@_attrs_define
class AdsChange:
    """One change to an ad account. `summary` holds figures (service, operations, resources, values), never sentences.
    za-326 r3: a change queued (or approved and waiting) while the network says its ad set is learning carries
    `learning` (`rule`: an `AdsAuditRun` `learning_held` code, `network`: the network's name; ZA326-FU: `bid_strategy`
    is the 14-day za-183 freeze, which in an `approve` class queues the change and a person's approval sends it). While
    it waits it also carries `learning_unread` (re-checks in a row that could not read the learning state) and
    `learning_since`; all three go when the wait ends (sent, refused, failed, withdrawn) or when the change is queued
    again and nothing holds it. A withdrawn change carries `withdrawn` (`by`, `at`). STALESUGG: a waiting change (or a
    proposal) whose campaign was removed, deleted or has ended, or whose ad group was removed, on any network, is
    withdrawn by Zinn® Ads itself — `rejected`, `decided_by` `zinn-ads`, `withdrawn` (`by` `zinn-ads`, `at`, `reason`
    `campaignEnded` · `adGroupRemoved`, and the `campaign` or `ad_group` id); it is never sent and never blocks the same
    item elsewhere. A waiting change whose campaign could not be read carries `stale` (`code` `targetUnread`, `at`)
    until it reads. A Microsoft website exclusion re-added by the hourly repair (PG2FIX) carries `reason:
    reapplied_after_concurrent_edit`. An automatic raise (AUTO3) carries `auto_action` (`cap_raise` za-141 ·
    `budget_raise` za-144), `campaign`, `campaign_id`, `from_micros`, `to_micros`, `cpa_micros`, `account_cpa_micros`
    and `lost_rank` or `lost_budget`, plus za-157's quality gate figures `quality_signal`, `quality_rate` and
    `quality_account_rate`. A conflicting negative keyword (za-182, `auto_action: negative_conflict`) carries `decision`
    (`pause_keywords` · `narrow_negative` · `remove_negative` · `move_to_campaigns`, with `keep_campaigns` `id`/`name`),
    `reasons` (`negative_newer` · `owner_kept` · `shared_list` · `waste_negative` · `keyword_converts` · `keyword_newer`
    · `keyword_wins` · `list_reaches_sibling`), `negative` (`text`, `match`, `level` campaign · ad_group · list ·
    account, `where`, `resource`), `blocked` (up to 20 keywords: `text`, `match`, `campaign`, `ad_group`, `resource`)
    and `blocked_count`. A write that would ADD a negative blocking an enabled keyword is refused before it is sent or
    queued, whoever asked. A new keyword the audit adds (za-81, `auto_action: new_keyword`) carries `keyword`,
    `campaign`, `campaign_id`, `ad_group`, `clicks`, `conversions`, `est_daily_micros` and `currency`; when approved it
    is checked for collisions once more as it is sent, and refused (`error` starting `collides:`) when it would take
    searches from another ad group. A conversion-goal change (za-78, `auto_action: primary_goal`) carries `goal_action`
    (the conversion action's name), `goal_category`, `goal_primary` (the new flag), `goal_rule` (`outcome_secondary` ·
    `soft_primary`) and `goal_recorded` (its 30-day count); it is approve-first always, and refused (`error`
    `goalStarves`, figures in `goal_check`: `recording_now`, `recording_after`) when it would leave no primary
    conversion action that records — whoever approved it; `error` `goalUnreadable` (no `goal_check`) when the account's
    conversion actions could not be read to check it. za-70: every change on a customer's account that adds a negative
    keyword or a keyword is replayed by the collision simulator first, and the replay is kept in `collision`:
    `checked_at`, `unread` (the account could not be read — a collision, never "clean"), `changes` (each `kind` negative
    · keyword, `text`, `match`, `ad_group`), `collisions` (each `kind` keyword · converted · main · growing · competes ·
    takes, `text`, `campaign`, `ad_group`) with `collisions_total`, `hits` (up to 10 searches of the last 30 days with a
    click or a conversion it would block or compete for: `term`, `campaign`, `ad_group`, `clicks`, `conversions_milli`)
    with `hits_total`, `clicks` and `conversions_milli` (totals). A colliding change is never sent by itself: with the
    connection's `collision_mode` `approve` it waits in the queue, and a person's approval sends it only when a fresh
    replay finds no collision they were not shown; otherwise, and with `refuse`, it is refused (`error` `collides`).
    When the account could not be read for the replay (`collision.unread`) an approval, or `refuse`, refuses it
    `collisionUnread` — nothing established, asked again once the account reads. za-213 (site-to-ad sync for a site
    hosted with us, `proposed_by: site-sync`): `auto_action: site_sync` is an ad text edit writing a hosted page's new
    price (`url`, `old_price_minor`, `new_price_minor`, `currency`, integer minor units); `auto_action: site_sync_pause`
    pauses the ads of a page whose offer ended (`url`).

        Attributes:
            id (UUID):
            org_id (UUID):
            connection_id (UUID):
            action_class (str):
            status (AdsChangeStatus):
            summary (AdsChangeSummary): What the change does, for the card. SERVEWATCH adds `serving_check` (a bid-strategy
                switch simulated before the send: `verdict` ok · unknown · starves, `strategy`, `reason`, `ceiling_micros`,
                `need_micros`, `reach_pct` of the searches the ceiling can win, `raise_to_micros`, `fix`), `restores_served` (a
                serving-watch revert of the change that stopped a campaign) and `converting_removal` (a removal of campaigns
                that produced `share_pct`% of the account's results in 30 days: `campaigns`, `share_pct`, `conversions` — an
                automatic one waits for a person). za-327 adds `ceiling_check` (a CPC ceiling judged before the send against the
                campaign's measured 30-day average CPC, the top-of-page estimate and the break-even CPC, target CPA x conversion
                rate: `verdict` ok · refuse · notJudged, `kind` maxClicks · targetImpressionShare · manualCpc · microsoftMaxCpc
                · microsoftKeywordBid, `ceiling_micros`, `avg_cpc_micros`, `top_micros`, `break_even_micros`, `line_micros` the
                owner row's line max(2x average CPC, top-of-page high) rounded down to the currency's billable unit,
                `suggest_micros` the priced fix (0 when no ceiling of one billable unit passes), `cut_micros` what it takes off
                the most a click costs, `no_fix` true when no ceiling passes (pause the campaign or raise its target),
                `strategy_id` the portfolio bid strategy whose ceiling it is, `reasons` aboveAverage · aboveTopOfPage ·
                aboveBreakEven · noData · unreadable, `notes` accountFigures (a Microsoft keyword judged on the whole account:
                its campaign could not be read) · placementUnreadable (a Target impression share ceiling held to break-even: its
                placement could not be read) — refused above the line or above break-even; also kept on a change that was SENT
                (an automatic one, or one a person approved) when it was not judged or carries a note; an Undo or serving-watch
                revert that raises a ceiling is judged too). UNDOSTRAT adds `bidding_before` on a change that alters a
                campaign's bidding: one entry per campaign (`resource`, `type` the bidding strategy type, `portfolio` a
                portfolio strategy's resource or `settings` the strategy's own values — `location`, `locationFractionMicros`,
                `cpcBidCeilingMicros`, `cpcBidFloorMicros`, `targetCpaMicros`, `targetRoas`, `enhancedCpcEnabled`), read before
                the send. Its Undo restores exactly that, and is marked undone only when Google reads it back. za-323 adds
                `keywordSanity`: the keywords the keyword sanity gate took out of the request, each `{text, code}` with `code`
                keywordFragment (only stopwords, comparison or generic words) · keywordOneWord (a phrase or broad keyword with
                fewer than two meaningful words and no name the account knows) · keywordRivalNotName (a keyword about a rival
                with no rival named). A refused change's `error` leads with the same code. GATE-PERSON r4 adds `about`
                `{campaign, keyword}`: the campaign or keyword the change was proposed about (a budget or keyword criterion does
                not name it), so an approval by an API key or MCP is still bound by a pin or hold set after it was queued
                (`error` `decisionPinned` / `decisionHeld`, or `decisionUnread` when the campaigns a budget serves could not be
                read). GATE-PERSON r5: a Microsoft, X, Meta or ChatGPT budget or bid change that names no campaign the pins and
                holds can see, approved by an API key or MCP while anything is pinned or held, is refused `decisionUnread` too.
                GATE-PERSON r6: a Google bid change that names an ad group, an ad group criterion or bid modifier, or a
                portfolio bid strategy is judged on the campaigns read as serving it (`decisionPinned` / `decisionHeld`);
                unreadable, or naming no campaign at all, is refused `decisionUnread`. GATE-PERSON r7: while anything is held, a
                change of any other kind (keyword, negative, ad, asset, pause) that names only an ad group or something in one
                is judged on that ad group's campaign the same way (`decisionHeld` / `decisionUnread`). GATE-PERSON r8: while
                anything is held, a change naming a shared set (a shared negative list entry, the set, the account-level list's
                link), automatic or approved by an API key or MCP, is judged on every campaign the set reaches (`decisionHeld` /
                `decisionUnread`). GATE-PERSON r9: every resource resolves to its campaign first — a Performance Max asset group
                and anything in one, a budget, a strategy; a kind with no campaign (an account-level asset, conversion goal,
                negative list unlink, experiment promote) reaches every held campaign. A Microsoft shared negative list
                associated with a held campaign takes no item. Only a person's approval or Apply passes. An AUTOMATIC change to
                a shared list that reaches a held campaign (the za-333 sync) is kept `pending` for a person instead of refused,
                with `summary.heldForPerson` `{code: decisionHeld, campaign_id}`. GATE-PERSON r10: an ad (`ads/<id>`) is read to
                its campaign; an AUTOMATIC ad change (final URL, display path, status) reaching a held campaign is kept
                `pending` the same way, and one elsewhere is sent. An existing asset's update reaches every held campaign. When
                the customer releases the hold, a change still kept for a person on that campaign is closed `refused` with
                `error` `holdReleased` (the next audit makes the change itself). GATE-PERSON-FU: a change kept for a person also
                carries `summary.held_campaign_name` (the held campaign's name, "" when it could not be read) and, for an ad
                change, `summary.ad_edits` `[{ad, field (final_url|path1|path2|status), from, to}]` (at most 20; `from` is null
                when the ad's current value could not be read) with `summary.ad_edits_total`.
            budget_delta_minor (int | None):
            proposed_by (str): Who proposed the change: who stored it (`user:<id>`, `autopilot`, `mcp:<id>`, `apikey:<id>`,
                …) — except a member of our staff, who reads `support` and never their id (VERIFY-ADSACTOR: an impersonated
                write is recorded as the staff member); a reseller's sign-in into this account (`apikey:<reseller key>` or the
                reseller's own `user:<id>`) reads the reseller's display name — `support` when that actor's sign-ins reach the
                clients of more than one parent, or its org is gone (ACTORS7, VERIFY-ACTORS7).
            proposed_by_kind (AdsChangeProposedByKindType1 | AdsChangeProposedByKindType2Type1 |
                AdsChangeProposedByKindType3Type1 | None): PROPOSERKIND: who proposed the change, as a kind the screen
                translates — the same words as a decision's `decided_by_kind`. `person` a member of this account's org; `agency`
                a member of the parent (reseller) org or the parent org's API key (a reseller's sign-in); `support` our staff;
                `integration` this org's own API key; `assistant` the customer's AI assistant over MCP; `ask` Ask Zinn® Ads'
                one-click fix on a question; `automatic` one of Zinn® Ads' own producers (the autopilot, the audit, a rule, …);
                `other` a person or key that is none of these (deleted). Stored when the change is proposed, so a later change
                of membership never rewrites it. `null` = the proposer cannot be classified (free text, or a person or key on a
                change made before 2026-11-15): show `proposed_by`.
            proposed_at (datetime.datetime):
            decided_by (str): Who approved or declined it (`autopilot` when the audit made it by itself; a person who
                applied the audit's one-click suggestion is named here although `proposed_by` stays `autopilot`, WALK239): who
                stored it (`user:<id>`, `autopilot`, `mcp:<id>`, `apikey:<id>`, …) — except a member of our staff, who reads
                `support` and never their id (VERIFY-ADSACTOR: an impersonated write is recorded as the staff member); a
                reseller's sign-in into this account (`apikey:<reseller key>` or the reseller's own `user:<id>`) reads the
                reseller's display name — `support` when that actor's sign-ins reach the clients of more than one parent, or its
                org is gone (ACTORS7, VERIFY-ACTORS7).
            decided_at (datetime.datetime | None):
            applied_at (datetime.datetime | None):
            undoable (bool):
            undo_until (datetime.datetime | None):
            undone_at (datetime.datetime | None):
            error (str): Why the change was not sent, its CODE leading (`ceiling`, `killed`, `paused`, `holdReleased` —
                GATE-PERSON r10: kept for a person while its campaign was held, and the hold was released, so the automatic path
                makes it instead — `disconnected`, `standing: …`, `needsReconnect`, `adBelowGood`, `xWritesOff`, za-70
                `collides` — the collision simulator found what `summary.collision` names — or `collisionUnread` — the account
                could not be read for the replay — and za-10 `convertingSearch: …` — a negative keyword that would block a
                search with a conversion in the last 30 days, refused at the send even when a person approved it; SERVEWATCH
                `strategyStarves` — a bid-strategy switch whose ceiling or bids cannot win most of the campaign's searches
                against Google's own top-of-page estimates, refused whoever asked, its figures in `summary.serving_check`;
                za-327 `ceilingAboveLine` — a CPC ceiling above max(2x the 30-day average CPC, the top-of-page estimate) or
                above the break-even CPC, refused whoever asked, its figures in `summary.ceiling_check`; UNDOSTRAT, on an
                APPLIED change whose Undo puts a bid strategy back: `killed` · `paused` · `standing` · `strategyStarves`
                followed by `: undo refused` — the restore passes the kill switch, good standing and the same simulation — and
                `undoReadBackDiffers: <campaigns>`, the strategy Google read back after the Undo is not
                `summary.bidding_before`, so the change stays applied and its Undo can be sent again); otherwise the network's
                own sentence. Empty when nothing went wrong.
            decision_reason (str | Unset): za-104: the reason given with the decision. An agency's client must give one to
                reject on the approval portal; `decided_by` then reads `client-portal:<link id>:<the name they typed>`. Empty
                otherwise.
    """

    id: UUID
    org_id: UUID
    connection_id: UUID
    action_class: str
    status: AdsChangeStatus
    summary: AdsChangeSummary
    budget_delta_minor: int | None
    proposed_by: str
    proposed_by_kind: (
        AdsChangeProposedByKindType1 | AdsChangeProposedByKindType2Type1 | AdsChangeProposedByKindType3Type1 | None
    )
    proposed_at: datetime.datetime
    decided_by: str
    decided_at: datetime.datetime | None
    applied_at: datetime.datetime | None
    undoable: bool
    undo_until: datetime.datetime | None
    undone_at: datetime.datetime | None
    error: str
    decision_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        connection_id = str(self.connection_id)

        action_class = self.action_class

        status = self.status.value

        summary = self.summary.to_dict()

        budget_delta_minor: int | None
        budget_delta_minor = self.budget_delta_minor

        proposed_by = self.proposed_by

        proposed_by_kind: None | str
        if isinstance(self.proposed_by_kind, AdsChangeProposedByKindType1):
            proposed_by_kind = self.proposed_by_kind.value
        elif isinstance(self.proposed_by_kind, AdsChangeProposedByKindType2Type1):
            proposed_by_kind = self.proposed_by_kind.value
        elif isinstance(self.proposed_by_kind, AdsChangeProposedByKindType3Type1):
            proposed_by_kind = self.proposed_by_kind.value
        else:
            proposed_by_kind = self.proposed_by_kind

        proposed_at = self.proposed_at.isoformat()

        decided_by = self.decided_by

        decided_at: None | str
        if isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        applied_at: None | str
        if isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        undoable = self.undoable

        undo_until: None | str
        if isinstance(self.undo_until, datetime.datetime):
            undo_until = self.undo_until.isoformat()
        else:
            undo_until = self.undo_until

        undone_at: None | str
        if isinstance(self.undone_at, datetime.datetime):
            undone_at = self.undone_at.isoformat()
        else:
            undone_at = self.undone_at

        error = self.error

        decision_reason = self.decision_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "connection_id": connection_id,
                "action_class": action_class,
                "status": status,
                "summary": summary,
                "budget_delta_minor": budget_delta_minor,
                "proposed_by": proposed_by,
                "proposed_by_kind": proposed_by_kind,
                "proposed_at": proposed_at,
                "decided_by": decided_by,
                "decided_at": decided_at,
                "applied_at": applied_at,
                "undoable": undoable,
                "undo_until": undo_until,
                "undone_at": undone_at,
                "error": error,
            }
        )
        if decision_reason is not UNSET:
            field_dict["decision_reason"] = decision_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_change_summary import AdsChangeSummary  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        connection_id = UUID(d.pop("connection_id"))

        action_class = d.pop("action_class")

        status = AdsChangeStatus(d.pop("status"))

        summary = AdsChangeSummary.from_dict(d.pop("summary"))

        def _parse_budget_delta_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        budget_delta_minor = _parse_budget_delta_minor(d.pop("budget_delta_minor"))

        proposed_by = d.pop("proposed_by")

        def _parse_proposed_by_kind(
            data: object,
        ) -> (
            AdsChangeProposedByKindType1 | AdsChangeProposedByKindType2Type1 | AdsChangeProposedByKindType3Type1 | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                proposed_by_kind_type_1 = AdsChangeProposedByKindType1(data)

                return proposed_by_kind_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                proposed_by_kind_type_2_type_1 = AdsChangeProposedByKindType2Type1(data)

                return proposed_by_kind_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                proposed_by_kind_type_3_type_1 = AdsChangeProposedByKindType3Type1(data)

                return proposed_by_kind_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                AdsChangeProposedByKindType1
                | AdsChangeProposedByKindType2Type1
                | AdsChangeProposedByKindType3Type1
                | None,
                data,
            )

        proposed_by_kind = _parse_proposed_by_kind(d.pop("proposed_by_kind"))

        proposed_at = datetime.datetime.fromisoformat(d.pop("proposed_at"))

        decided_by = d.pop("decided_by")

        def _parse_decided_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        decided_at = _parse_decided_at(d.pop("decided_at"))

        def _parse_applied_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        applied_at = _parse_applied_at(d.pop("applied_at"))

        undoable = d.pop("undoable")

        def _parse_undo_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undo_until_type_0 = datetime.datetime.fromisoformat(data)

                return undo_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        undo_until = _parse_undo_until(d.pop("undo_until"))

        def _parse_undone_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undone_at_type_0 = datetime.datetime.fromisoformat(data)

                return undone_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        undone_at = _parse_undone_at(d.pop("undone_at"))

        error = d.pop("error")

        decision_reason = d.pop("decision_reason", UNSET)

        ads_change = cls(
            id=id,
            org_id=org_id,
            connection_id=connection_id,
            action_class=action_class,
            status=status,
            summary=summary,
            budget_delta_minor=budget_delta_minor,
            proposed_by=proposed_by,
            proposed_by_kind=proposed_by_kind,
            proposed_at=proposed_at,
            decided_by=decided_by,
            decided_at=decided_at,
            applied_at=applied_at,
            undoable=undoable,
            undo_until=undo_until,
            undone_at=undone_at,
            error=error,
            decision_reason=decision_reason,
        )

        ads_change.additional_properties = d
        return ads_change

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
