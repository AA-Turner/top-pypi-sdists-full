from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.act_on_ads_email_link_response_200_action import ActOnAdsEmailLinkResponse200Action
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_change import AdsChange
    from ..models.ads_finding import AdsFinding
    from ..models.ads_shield_exclusion import AdsShieldExclusion


T = TypeVar("T", bound="ActOnAdsEmailLinkResponse200")


@_attrs_define
class ActOnAdsEmailLinkResponse200:
    """
    Attributes:
        action (ActOnAdsEmailLinkResponse200Action):
        change (AdsChange | Unset): One change to an ad account. `summary` holds figures (service, operations,
            resources, values), never sentences. za-326 r3: a change queued (or approved and waiting) while the network says
            its ad set is learning carries `learning` (`rule`: an `AdsAuditRun` `learning_held` code, `network`: the
            network's name; ZA326-FU: `bid_strategy` is the 14-day za-183 freeze, which in an `approve` class queues the
            change and a person's approval sends it). While it waits it also carries `learning_unread` (re-checks in a row
            that could not read the learning state) and `learning_since`; all three go when the wait ends (sent, refused,
            failed, withdrawn) or when the change is queued again and nothing holds it. A withdrawn change carries
            `withdrawn` (`by`, `at`). STALESUGG: a waiting change (or a proposal) whose campaign was removed, deleted or has
            ended, or whose ad group was removed, on any network, is withdrawn by Zinn® Ads itself — `rejected`,
            `decided_by` `zinn-ads`, `withdrawn` (`by` `zinn-ads`, `at`, `reason` `campaignEnded` · `adGroupRemoved`, and
            the `campaign` or `ad_group` id); it is never sent and never blocks the same item elsewhere. A waiting change
            whose campaign could not be read carries `stale` (`code` `targetUnread`, `at`) until it reads. A Microsoft
            website exclusion re-added by the hourly repair (PG2FIX) carries `reason: reapplied_after_concurrent_edit`. An
            automatic raise (AUTO3) carries `auto_action` (`cap_raise` za-141 · `budget_raise` za-144), `campaign`,
            `campaign_id`, `from_micros`, `to_micros`, `cpa_micros`, `account_cpa_micros` and `lost_rank` or `lost_budget`,
            plus za-157's quality gate figures `quality_signal`, `quality_rate` and `quality_account_rate`. A conflicting
            negative keyword (za-182, `auto_action: negative_conflict`) carries `decision` (`pause_keywords` ·
            `narrow_negative` · `remove_negative` · `move_to_campaigns`, with `keep_campaigns` `id`/`name`), `reasons`
            (`negative_newer` · `owner_kept` · `shared_list` · `waste_negative` · `keyword_converts` · `keyword_newer` ·
            `keyword_wins` · `list_reaches_sibling`), `negative` (`text`, `match`, `level` campaign · ad_group · list ·
            account, `where`, `resource`), `blocked` (up to 20 keywords: `text`, `match`, `campaign`, `ad_group`,
            `resource`) and `blocked_count`. A write that would ADD a negative blocking an enabled keyword is refused before
            it is sent or queued, whoever asked. A new keyword the audit adds (za-81, `auto_action: new_keyword`) carries
            `keyword`, `campaign`, `campaign_id`, `ad_group`, `clicks`, `conversions`, `est_daily_micros` and `currency`;
            when approved it is checked for collisions once more as it is sent, and refused (`error` starting `collides:`)
            when it would take searches from another ad group. A conversion-goal change (za-78, `auto_action: primary_goal`)
            carries `goal_action` (the conversion action's name), `goal_category`, `goal_primary` (the new flag),
            `goal_rule` (`outcome_secondary` · `soft_primary`) and `goal_recorded` (its 30-day count); it is approve-first
            always, and refused (`error` `goalStarves`, figures in `goal_check`: `recording_now`, `recording_after`) when it
            would leave no primary conversion action that records — whoever approved it; `error` `goalUnreadable` (no
            `goal_check`) when the account's conversion actions could not be read to check it. za-70: every change on a
            customer's account that adds a negative keyword or a keyword is replayed by the collision simulator first, and
            the replay is kept in `collision`: `checked_at`, `unread` (the account could not be read — a collision, never
            "clean"), `changes` (each `kind` negative · keyword, `text`, `match`, `ad_group`), `collisions` (each `kind`
            keyword · converted · main · growing · competes · takes, `text`, `campaign`, `ad_group`) with
            `collisions_total`, `hits` (up to 10 searches of the last 30 days with a click or a conversion it would block or
            compete for: `term`, `campaign`, `ad_group`, `clicks`, `conversions_milli`) with `hits_total`, `clicks` and
            `conversions_milli` (totals). A colliding change is never sent by itself: with the connection's `collision_mode`
            `approve` it waits in the queue, and a person's approval sends it only when a fresh replay finds no collision
            they were not shown; otherwise, and with `refuse`, it is refused (`error` `collides`). When the account could
            not be read for the replay (`collision.unread`) an approval, or `refuse`, refuses it `collisionUnread` — nothing
            established, asked again once the account reads. za-213 (site-to-ad sync for a site hosted with us,
            `proposed_by: site-sync`): `auto_action: site_sync` is an ad text edit writing a hosted page's new price (`url`,
            `old_price_minor`, `new_price_minor`, `currency`, integer minor units); `auto_action: site_sync_pause` pauses
            the ads of a page whose offer ended (`url`).
        finding (AdsFinding | Unset): FINDALL1 (za-211) — one thing the daily audit found on the account, in figures.
            Money is in micros of `figures.currency` (the ad account's).
        exclusion (AdsShieldExclusion | Unset):
    """

    action: ActOnAdsEmailLinkResponse200Action
    change: AdsChange | Unset = UNSET
    finding: AdsFinding | Unset = UNSET
    exclusion: AdsShieldExclusion | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        change: dict[str, Any] | Unset = UNSET
        if not isinstance(self.change, Unset):
            change = self.change.to_dict()

        finding: dict[str, Any] | Unset = UNSET
        if not isinstance(self.finding, Unset):
            finding = self.finding.to_dict()

        exclusion: dict[str, Any] | Unset = UNSET
        if not isinstance(self.exclusion, Unset):
            exclusion = self.exclusion.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
            }
        )
        if change is not UNSET:
            field_dict["change"] = change
        if finding is not UNSET:
            field_dict["finding"] = finding
        if exclusion is not UNSET:
            field_dict["exclusion"] = exclusion

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_change import AdsChange  # noqa: PLC0415
        from ..models.ads_finding import AdsFinding  # noqa: PLC0415
        from ..models.ads_shield_exclusion import AdsShieldExclusion  # noqa: PLC0415

        d = dict(src_dict)
        action = ActOnAdsEmailLinkResponse200Action(d.pop("action"))

        _change = d.pop("change", UNSET)
        change: AdsChange | Unset
        if isinstance(_change, Unset):
            change = UNSET
        else:
            change = AdsChange.from_dict(_change)

        _finding = d.pop("finding", UNSET)
        finding: AdsFinding | Unset
        if isinstance(_finding, Unset):
            finding = UNSET
        else:
            finding = AdsFinding.from_dict(_finding)

        _exclusion = d.pop("exclusion", UNSET)
        exclusion: AdsShieldExclusion | Unset
        if isinstance(_exclusion, Unset):
            exclusion = UNSET
        else:
            exclusion = AdsShieldExclusion.from_dict(_exclusion)

        act_on_ads_email_link_response_200 = cls(
            action=action,
            change=change,
            finding=finding,
            exclusion=exclusion,
        )

        act_on_ads_email_link_response_200.additional_properties = d
        return act_on_ads_email_link_response_200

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
