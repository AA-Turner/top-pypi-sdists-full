from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_event_report_request_events_item import SiteEventReportRequestEventsItem


T = TypeVar("T", bound="SiteEventReportRequest")


@_attrs_define
class SiteEventReportRequest:
    """What a site's Zinn® plugin reports about itself (docs/85 §6.2).

    Attributes:
        site (str): The site's own `home_url()`. **An untrusted claim** — it selects which site's derived secret the
            signature is checked against, and nothing more. The organisation is taken from the resolved site, never from
            this body. Example: https://acme.example/.
        php_version (str | Unset): The PHP version the site is running. The engine raises a `php_version_changed` event
            when it differs from the last one reported — a change is detectable by **comparison** rather than by
            instrumenting the code that changes it, which also catches a change made outside the platform. Example: 8.3.14.
        events (list[SiteEventReportRequestEventsItem] | Unset): A batch. WordPress bulk-updating 40 plugins fires one
            `upgrader_process_complete` describing all of them, so a batch is the normal case, not the edge case.

            `deploy` is rejected here along with anything unknown: it is owned by the deployment history and merged at read
            time.
    """

    site: str
    php_version: str | Unset = UNSET
    events: list[SiteEventReportRequestEventsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site = self.site

        php_version = self.php_version

        events: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.events, Unset):
            events = []
            for events_item_data in self.events:
                events_item = events_item_data.to_dict()
                events.append(events_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site": site,
            }
        )
        if php_version is not UNSET:
            field_dict["php_version"] = php_version
        if events is not UNSET:
            field_dict["events"] = events

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_event_report_request_events_item import SiteEventReportRequestEventsItem  # noqa: PLC0415

        d = dict(src_dict)
        site = d.pop("site")

        php_version = d.pop("php_version", UNSET)

        _events = d.pop("events", UNSET)
        events: list[SiteEventReportRequestEventsItem] | Unset = UNSET
        if _events is not UNSET:
            events = []
            for events_item_data in _events:
                events_item = SiteEventReportRequestEventsItem.from_dict(events_item_data)

                events.append(events_item)

        site_event_report_request = cls(
            site=site,
            php_version=php_version,
            events=events,
        )

        site_event_report_request.additional_properties = d
        return site_event_report_request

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
