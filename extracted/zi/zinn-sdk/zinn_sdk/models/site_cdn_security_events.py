from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_cdn_security_event import SiteCdnSecurityEvent


T = TypeVar("T", bound="SiteCdnSecurityEvents")


@_attrs_define
class SiteCdnSecurityEvents:
    """
    Attributes:
        site_id (UUID):
        supported (bool):
        hours (int):
        events (list[SiteCdnSecurityEvent]):
    """

    site_id: UUID
    supported: bool
    hours: int
    events: list[SiteCdnSecurityEvent]

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        supported = self.supported

        hours = self.hours

        events = []
        for events_item_data in self.events:
            events_item = events_item_data.to_dict()
            events.append(events_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "supported": supported,
                "hours": hours,
                "events": events,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cdn_security_event import SiteCdnSecurityEvent  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        supported = d.pop("supported")

        hours = d.pop("hours")

        events = []
        _events = d.pop("events")
        for events_item_data in _events:
            events_item = SiteCdnSecurityEvent.from_dict(events_item_data)

            events.append(events_item)

        site_cdn_security_events = cls(
            site_id=site_id,
            supported=supported,
            hours=hours,
            events=events,
        )

        return site_cdn_security_events
