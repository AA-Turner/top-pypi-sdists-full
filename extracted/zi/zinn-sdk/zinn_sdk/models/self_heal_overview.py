from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.box_incident import BoxIncident
    from ..models.box_watch import BoxWatch
    from ..models.htaccess_case import HtaccessCase
    from ..models.self_heal_overview_watch import SelfHealOverviewWatch
    from ..models.self_heal_policy import SelfHealPolicy
    from ..models.site_heal_episode import SiteHealEpisode
    from ..models.turnstile_autoprotected_site import TurnstileAutoprotectedSite
    from ..models.wp_core_stuck_site import WpCoreStuckSite


T = TypeVar("T", bound="SelfHealOverview")


@_attrs_define
class SelfHealOverview:
    """
    Attributes:
        policy (SelfHealPolicy): The self-healers' switchboard (docs/958) — one row, read at every step. `box*` govern
            dead-box recovery (detection needs `boxDownObservations` all-silent readings spanning `boxDownMinSeconds`; at
            most `boxMaxPowerActionsPerDay` power actions per box per 24 h; a provider ticket after `boxPowerWaitSeconds`; a
            rebuild from backups after `boxRebuildAfterSeconds` — automatic only with `boxAutoRebuild`, otherwise staff are
            paged to approve). `site*` govern site self-repair (at most `siteMaxEpisodesPerDay` repair episodes per site per
            24 h; customers e-mailed when `siteNotifyCustomers`). `htaccess*` govern the `.htaccess` size guard (docs/1252
            §2): a site-root `.htaccess` at or over `htaccessLimitBytes` opens a case and e-mails the customer; still over
            after `htaccessGraceHours` the site is suspended, biggest first, at most `htaccessMaxSuspensionsPerPass` per
            hourly pass; it is put back when the file shrinks.
        watch (SelfHealOverviewWatch):
        boxes (list[BoxWatch]):
        open_incidents (int):
        incidents (list[BoxIncident]):
        episodes (list[SiteHealEpisode]):
        htaccess_cases (list[HtaccessCase] | Unset): Open `.htaccess` cases plus every case opened in the last 7 days.
        wp_core_stuck (list[WpCoreStuckSite] | Unset): WordPress sites whose core has been below the release their
            update setting should have reached for 3+ days (WordPress's own automatic update keeps failing; docs/1252 §4),
            oldest first, at most 100. `wpCoreStuckCount` is the full count.
        wp_core_stuck_count (int | Unset):
        turnstile_autoprotected (list[TurnstileAutoprotectedSite] | Unset): Sites Turnstile autoprotect switched on in
            the last 7 days (docs/1252 §6), newest first, at most 100. `reason` is `abuse` (5+ spam holds through its forms
            in 24 h) or `new_site` (a new WordPress site with a form plugin). A site whose owner has since flipped the
            switch drops off the list.
    """

    policy: SelfHealPolicy
    watch: SelfHealOverviewWatch
    boxes: list[BoxWatch]
    open_incidents: int
    incidents: list[BoxIncident]
    episodes: list[SiteHealEpisode]
    htaccess_cases: list[HtaccessCase] | Unset = UNSET
    wp_core_stuck: list[WpCoreStuckSite] | Unset = UNSET
    wp_core_stuck_count: int | Unset = UNSET
    turnstile_autoprotected: list[TurnstileAutoprotectedSite] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        policy = self.policy.to_dict()

        watch = self.watch.to_dict()

        boxes = []
        for boxes_item_data in self.boxes:
            boxes_item = boxes_item_data.to_dict()
            boxes.append(boxes_item)

        open_incidents = self.open_incidents

        incidents = []
        for incidents_item_data in self.incidents:
            incidents_item = incidents_item_data.to_dict()
            incidents.append(incidents_item)

        episodes = []
        for episodes_item_data in self.episodes:
            episodes_item = episodes_item_data.to_dict()
            episodes.append(episodes_item)

        htaccess_cases: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.htaccess_cases, Unset):
            htaccess_cases = []
            for htaccess_cases_item_data in self.htaccess_cases:
                htaccess_cases_item = htaccess_cases_item_data.to_dict()
                htaccess_cases.append(htaccess_cases_item)

        wp_core_stuck: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.wp_core_stuck, Unset):
            wp_core_stuck = []
            for wp_core_stuck_item_data in self.wp_core_stuck:
                wp_core_stuck_item = wp_core_stuck_item_data.to_dict()
                wp_core_stuck.append(wp_core_stuck_item)

        wp_core_stuck_count = self.wp_core_stuck_count

        turnstile_autoprotected: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.turnstile_autoprotected, Unset):
            turnstile_autoprotected = []
            for turnstile_autoprotected_item_data in self.turnstile_autoprotected:
                turnstile_autoprotected_item = turnstile_autoprotected_item_data.to_dict()
                turnstile_autoprotected.append(turnstile_autoprotected_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "policy": policy,
                "watch": watch,
                "boxes": boxes,
                "openIncidents": open_incidents,
                "incidents": incidents,
                "episodes": episodes,
            }
        )
        if htaccess_cases is not UNSET:
            field_dict["htaccessCases"] = htaccess_cases
        if wp_core_stuck is not UNSET:
            field_dict["wpCoreStuck"] = wp_core_stuck
        if wp_core_stuck_count is not UNSET:
            field_dict["wpCoreStuckCount"] = wp_core_stuck_count
        if turnstile_autoprotected is not UNSET:
            field_dict["turnstileAutoprotected"] = turnstile_autoprotected

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.box_incident import BoxIncident  # noqa: PLC0415
        from ..models.box_watch import BoxWatch  # noqa: PLC0415
        from ..models.htaccess_case import HtaccessCase  # noqa: PLC0415
        from ..models.self_heal_overview_watch import SelfHealOverviewWatch  # noqa: PLC0415
        from ..models.self_heal_policy import SelfHealPolicy  # noqa: PLC0415
        from ..models.site_heal_episode import SiteHealEpisode  # noqa: PLC0415
        from ..models.turnstile_autoprotected_site import TurnstileAutoprotectedSite  # noqa: PLC0415
        from ..models.wp_core_stuck_site import WpCoreStuckSite  # noqa: PLC0415

        d = dict(src_dict)
        policy = SelfHealPolicy.from_dict(d.pop("policy"))

        watch = SelfHealOverviewWatch.from_dict(d.pop("watch"))

        boxes = []
        _boxes = d.pop("boxes")
        for boxes_item_data in _boxes:
            boxes_item = BoxWatch.from_dict(boxes_item_data)

            boxes.append(boxes_item)

        open_incidents = d.pop("openIncidents")

        incidents = []
        _incidents = d.pop("incidents")
        for incidents_item_data in _incidents:
            incidents_item = BoxIncident.from_dict(incidents_item_data)

            incidents.append(incidents_item)

        episodes = []
        _episodes = d.pop("episodes")
        for episodes_item_data in _episodes:
            episodes_item = SiteHealEpisode.from_dict(episodes_item_data)

            episodes.append(episodes_item)

        _htaccess_cases = d.pop("htaccessCases", UNSET)
        htaccess_cases: list[HtaccessCase] | Unset = UNSET
        if _htaccess_cases is not UNSET:
            htaccess_cases = []
            for htaccess_cases_item_data in _htaccess_cases:
                htaccess_cases_item = HtaccessCase.from_dict(htaccess_cases_item_data)

                htaccess_cases.append(htaccess_cases_item)

        _wp_core_stuck = d.pop("wpCoreStuck", UNSET)
        wp_core_stuck: list[WpCoreStuckSite] | Unset = UNSET
        if _wp_core_stuck is not UNSET:
            wp_core_stuck = []
            for wp_core_stuck_item_data in _wp_core_stuck:
                wp_core_stuck_item = WpCoreStuckSite.from_dict(wp_core_stuck_item_data)

                wp_core_stuck.append(wp_core_stuck_item)

        wp_core_stuck_count = d.pop("wpCoreStuckCount", UNSET)

        _turnstile_autoprotected = d.pop("turnstileAutoprotected", UNSET)
        turnstile_autoprotected: list[TurnstileAutoprotectedSite] | Unset = UNSET
        if _turnstile_autoprotected is not UNSET:
            turnstile_autoprotected = []
            for turnstile_autoprotected_item_data in _turnstile_autoprotected:
                turnstile_autoprotected_item = TurnstileAutoprotectedSite.from_dict(turnstile_autoprotected_item_data)

                turnstile_autoprotected.append(turnstile_autoprotected_item)

        self_heal_overview = cls(
            policy=policy,
            watch=watch,
            boxes=boxes,
            open_incidents=open_incidents,
            incidents=incidents,
            episodes=episodes,
            htaccess_cases=htaccess_cases,
            wp_core_stuck=wp_core_stuck,
            wp_core_stuck_count=wp_core_stuck_count,
            turnstile_autoprotected=turnstile_autoprotected,
        )

        self_heal_overview.additional_properties = d
        return self_heal_overview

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
