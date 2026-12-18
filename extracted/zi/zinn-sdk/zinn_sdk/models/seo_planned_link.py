from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_planned_link_state import SeoPlannedLinkState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_planned_link_monitor_type_0 import SeoPlannedLinkMonitorType0


T = TypeVar("T", bound="SeoPlannedLink")


@_attrs_define
class SeoPlannedLink:
    """
    Attributes:
        id (UUID):
        tier (int): 1 points at the site, 2 points at a tier-1 link.
        target_url (str):
        anchor (str):
        anchor_class (str): `brand`, `url`, `generic`, `partial`, `exact` and so on.
        link_type (str):
        dofollow (bool):
        source_domain (str): The vetted site this link comes from (an approved guest-post vendor or a free directory);
            empty while no source in the pools fits yet.
        scheduled_on (datetime.date):
        state (SeoPlannedLinkState):
        live_url (str):
        monitor (None | SeoPlannedLinkMonitorType0 | Unset): The last monthly check of a placed link, null before the
            first one: the target link is still on the page, still followed, and whether Google has the page (`indexed` null
            = the index check could not answer, never "not indexed").
    """

    id: UUID
    tier: int
    target_url: str
    anchor: str
    anchor_class: str
    link_type: str
    dofollow: bool
    source_domain: str
    scheduled_on: datetime.date
    state: SeoPlannedLinkState
    live_url: str
    monitor: None | SeoPlannedLinkMonitorType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_planned_link_monitor_type_0 import SeoPlannedLinkMonitorType0  # noqa: PLC0415

        id = str(self.id)

        tier = self.tier

        target_url = self.target_url

        anchor = self.anchor

        anchor_class = self.anchor_class

        link_type = self.link_type

        dofollow = self.dofollow

        source_domain = self.source_domain

        scheduled_on = self.scheduled_on.isoformat()

        state = self.state.value

        live_url = self.live_url

        monitor: dict[str, Any] | None | Unset
        if isinstance(self.monitor, Unset):
            monitor = UNSET
        elif isinstance(self.monitor, SeoPlannedLinkMonitorType0):
            monitor = self.monitor.to_dict()
        else:
            monitor = self.monitor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "tier": tier,
                "target_url": target_url,
                "anchor": anchor,
                "anchor_class": anchor_class,
                "link_type": link_type,
                "dofollow": dofollow,
                "source_domain": source_domain,
                "scheduled_on": scheduled_on,
                "state": state,
                "live_url": live_url,
            }
        )
        if monitor is not UNSET:
            field_dict["monitor"] = monitor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_planned_link_monitor_type_0 import SeoPlannedLinkMonitorType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        tier = d.pop("tier")

        target_url = d.pop("target_url")

        anchor = d.pop("anchor")

        anchor_class = d.pop("anchor_class")

        link_type = d.pop("link_type")

        dofollow = d.pop("dofollow")

        source_domain = d.pop("source_domain")

        scheduled_on = datetime.date.fromisoformat(d.pop("scheduled_on"))

        state = SeoPlannedLinkState(d.pop("state"))

        live_url = d.pop("live_url")

        def _parse_monitor(data: object) -> None | SeoPlannedLinkMonitorType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                monitor_type_0 = SeoPlannedLinkMonitorType0.from_dict(data)

                return monitor_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoPlannedLinkMonitorType0 | Unset, data)

        monitor = _parse_monitor(d.pop("monitor", UNSET))

        seo_planned_link = cls(
            id=id,
            tier=tier,
            target_url=target_url,
            anchor=anchor,
            anchor_class=anchor_class,
            link_type=link_type,
            dofollow=dofollow,
            source_domain=source_domain,
            scheduled_on=scheduled_on,
            state=state,
            live_url=live_url,
            monitor=monitor,
        )

        seo_planned_link.additional_properties = d
        return seo_planned_link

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
