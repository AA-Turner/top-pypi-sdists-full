from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.status_page_snapshot_colours import StatusPageSnapshotColours
    from ..models.status_page_snapshot_incidents_item import StatusPageSnapshotIncidentsItem
    from ..models.status_page_snapshot_maintenance_item import StatusPageSnapshotMaintenanceItem
    from ..models.status_page_snapshot_monitors_item import StatusPageSnapshotMonitorsItem
    from ..models.status_page_snapshot_posts_item import StatusPageSnapshotPostsItem


T = TypeVar("T", bound="StatusPageSnapshot")


@_attrs_define
class StatusPageSnapshot:
    """
    Attributes:
        slug (str):
        title (str):
        monitors (list[StatusPageSnapshotMonitorsItem]):
        incidents (list[StatusPageSnapshotIncidentsItem]):
        incident_total (int):
        generated_at (datetime.datetime):
        intro (str | Unset):
        default_locale (str | Unset):
        timezone (str | Unset):
        theme (str | Unset):
        colours (StatusPageSnapshotColours | Unset):
        logo (str | Unset):
        favicon (str | Unset):
        show_response_times (bool | Unset):
        posts (list[StatusPageSnapshotPostsItem] | Unset): The customer's incident posts, open first, then ones resolved
            in the last 14 days.
        maintenance (list[StatusPageSnapshotMaintenanceItem] | Unset): Planned maintenance running now or starting
            within 7 days, earliest first. `monitor` is the public name of a monitor on this page, or empty for every
            monitor.
        canonical (str | Unset):
    """

    slug: str
    title: str
    monitors: list[StatusPageSnapshotMonitorsItem]
    incidents: list[StatusPageSnapshotIncidentsItem]
    incident_total: int
    generated_at: datetime.datetime
    intro: str | Unset = UNSET
    default_locale: str | Unset = UNSET
    timezone: str | Unset = UNSET
    theme: str | Unset = UNSET
    colours: StatusPageSnapshotColours | Unset = UNSET
    logo: str | Unset = UNSET
    favicon: str | Unset = UNSET
    show_response_times: bool | Unset = UNSET
    posts: list[StatusPageSnapshotPostsItem] | Unset = UNSET
    maintenance: list[StatusPageSnapshotMaintenanceItem] | Unset = UNSET
    canonical: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        title = self.title

        monitors = []
        for monitors_item_data in self.monitors:
            monitors_item = monitors_item_data.to_dict()
            monitors.append(monitors_item)

        incidents = []
        for incidents_item_data in self.incidents:
            incidents_item = incidents_item_data.to_dict()
            incidents.append(incidents_item)

        incident_total = self.incident_total

        generated_at = self.generated_at.isoformat()

        intro = self.intro

        default_locale = self.default_locale

        timezone = self.timezone

        theme = self.theme

        colours: dict[str, Any] | Unset = UNSET
        if not isinstance(self.colours, Unset):
            colours = self.colours.to_dict()

        logo = self.logo

        favicon = self.favicon

        show_response_times = self.show_response_times

        posts: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.posts, Unset):
            posts = []
            for posts_item_data in self.posts:
                posts_item = posts_item_data.to_dict()
                posts.append(posts_item)

        maintenance: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.maintenance, Unset):
            maintenance = []
            for maintenance_item_data in self.maintenance:
                maintenance_item = maintenance_item_data.to_dict()
                maintenance.append(maintenance_item)

        canonical = self.canonical

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "title": title,
                "monitors": monitors,
                "incidents": incidents,
                "incident_total": incident_total,
                "generated_at": generated_at,
            }
        )
        if intro is not UNSET:
            field_dict["intro"] = intro
        if default_locale is not UNSET:
            field_dict["default_locale"] = default_locale
        if timezone is not UNSET:
            field_dict["timezone"] = timezone
        if theme is not UNSET:
            field_dict["theme"] = theme
        if colours is not UNSET:
            field_dict["colours"] = colours
        if logo is not UNSET:
            field_dict["logo"] = logo
        if favicon is not UNSET:
            field_dict["favicon"] = favicon
        if show_response_times is not UNSET:
            field_dict["show_response_times"] = show_response_times
        if posts is not UNSET:
            field_dict["posts"] = posts
        if maintenance is not UNSET:
            field_dict["maintenance"] = maintenance
        if canonical is not UNSET:
            field_dict["canonical"] = canonical

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.status_page_snapshot_colours import StatusPageSnapshotColours  # noqa: PLC0415
        from ..models.status_page_snapshot_incidents_item import StatusPageSnapshotIncidentsItem  # noqa: PLC0415
        from ..models.status_page_snapshot_maintenance_item import StatusPageSnapshotMaintenanceItem  # noqa: PLC0415
        from ..models.status_page_snapshot_monitors_item import StatusPageSnapshotMonitorsItem  # noqa: PLC0415
        from ..models.status_page_snapshot_posts_item import StatusPageSnapshotPostsItem  # noqa: PLC0415

        d = dict(src_dict)
        slug = d.pop("slug")

        title = d.pop("title")

        monitors = []
        _monitors = d.pop("monitors")
        for monitors_item_data in _monitors:
            monitors_item = StatusPageSnapshotMonitorsItem.from_dict(monitors_item_data)

            monitors.append(monitors_item)

        incidents = []
        _incidents = d.pop("incidents")
        for incidents_item_data in _incidents:
            incidents_item = StatusPageSnapshotIncidentsItem.from_dict(incidents_item_data)

            incidents.append(incidents_item)

        incident_total = d.pop("incident_total")

        generated_at = datetime.datetime.fromisoformat(d.pop("generated_at"))

        intro = d.pop("intro", UNSET)

        default_locale = d.pop("default_locale", UNSET)

        timezone = d.pop("timezone", UNSET)

        theme = d.pop("theme", UNSET)

        _colours = d.pop("colours", UNSET)
        colours: StatusPageSnapshotColours | Unset
        if isinstance(_colours, Unset):
            colours = UNSET
        else:
            colours = StatusPageSnapshotColours.from_dict(_colours)

        logo = d.pop("logo", UNSET)

        favicon = d.pop("favicon", UNSET)

        show_response_times = d.pop("show_response_times", UNSET)

        _posts = d.pop("posts", UNSET)
        posts: list[StatusPageSnapshotPostsItem] | Unset = UNSET
        if _posts is not UNSET:
            posts = []
            for posts_item_data in _posts:
                posts_item = StatusPageSnapshotPostsItem.from_dict(posts_item_data)

                posts.append(posts_item)

        _maintenance = d.pop("maintenance", UNSET)
        maintenance: list[StatusPageSnapshotMaintenanceItem] | Unset = UNSET
        if _maintenance is not UNSET:
            maintenance = []
            for maintenance_item_data in _maintenance:
                maintenance_item = StatusPageSnapshotMaintenanceItem.from_dict(maintenance_item_data)

                maintenance.append(maintenance_item)

        canonical = d.pop("canonical", UNSET)

        status_page_snapshot = cls(
            slug=slug,
            title=title,
            monitors=monitors,
            incidents=incidents,
            incident_total=incident_total,
            generated_at=generated_at,
            intro=intro,
            default_locale=default_locale,
            timezone=timezone,
            theme=theme,
            colours=colours,
            logo=logo,
            favicon=favicon,
            show_response_times=show_response_times,
            posts=posts,
            maintenance=maintenance,
            canonical=canonical,
        )

        status_page_snapshot.additional_properties = d
        return status_page_snapshot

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
