from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_mode_state_layout_item import SiteModeStateLayoutItem
from ..models.site_mode_state_mode import SiteModeStateMode

T = TypeVar("T", bound="SiteModeState")


@_attrs_define
class SiteModeState:
    """
    Attributes:
        site_id (UUID):
        mode (SiteModeStateMode):
        search_listing (bool): Coming soon only. True lets search engines list the page (no `noindex`).
        allow_paths (list[str]): Paths that reach the real site while the page is shown.
        retry_after_seconds (int): Maintenance only. Sent as `Retry-After`.
        headline (str):
        message (str):
        template_key (str): The design the page wears; empty for the site's own seeded look.
        accent_colour (str): `#rrggbb`, or empty for the design's own.
        logo (str): Inline image data URI, or empty.
        launch_at (datetime.datetime | None): Countdown target (coming soon only).
        layout (list[SiteModeStateLayoutItem]): The order of the page's blocks, top to bottom; empty (the design's own
            order) or each of logo, headline, message, countdown and signup exactly once. A block with nothing to show is
            not drawn. Anything else is a 400.
        pending (bool): Chosen on the create-site form and not yet on the box; it goes up when the site is first live
            (Save applies it at once).
        capture_signups (bool): The coming-soon page shows an e-mail sign-up form for the site owner's own list. A
            visitor's address is stored only when they tick the unticked consent box.
        preview_url (None | str): Opens the real site for whoever has the link. `null` when live.
        updated_at (datetime.datetime | None):
        paused (bool): True when the customer paused the site (`pauseSite`): it shows the maintenance page, billing
            continues, and `resumeSite` puts back the mode it had before.
        paused_at (datetime.datetime | None):
    """

    site_id: UUID
    mode: SiteModeStateMode
    search_listing: bool
    allow_paths: list[str]
    retry_after_seconds: int
    headline: str
    message: str
    template_key: str
    accent_colour: str
    logo: str
    launch_at: datetime.datetime | None
    layout: list[SiteModeStateLayoutItem]
    pending: bool
    capture_signups: bool
    preview_url: None | str
    updated_at: datetime.datetime | None
    paused: bool
    paused_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        mode = self.mode.value

        search_listing = self.search_listing

        allow_paths = self.allow_paths

        retry_after_seconds = self.retry_after_seconds

        headline = self.headline

        message = self.message

        template_key = self.template_key

        accent_colour = self.accent_colour

        logo = self.logo

        launch_at: None | str
        if isinstance(self.launch_at, datetime.datetime):
            launch_at = self.launch_at.isoformat()
        else:
            launch_at = self.launch_at

        layout = []
        for layout_item_data in self.layout:
            layout_item = layout_item_data.value
            layout.append(layout_item)

        pending = self.pending

        capture_signups = self.capture_signups

        preview_url: None | str
        preview_url = self.preview_url

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        paused = self.paused

        paused_at: None | str
        if isinstance(self.paused_at, datetime.datetime):
            paused_at = self.paused_at.isoformat()
        else:
            paused_at = self.paused_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "mode": mode,
                "search_listing": search_listing,
                "allow_paths": allow_paths,
                "retry_after_seconds": retry_after_seconds,
                "headline": headline,
                "message": message,
                "template_key": template_key,
                "accent_colour": accent_colour,
                "logo": logo,
                "launch_at": launch_at,
                "layout": layout,
                "pending": pending,
                "capture_signups": capture_signups,
                "preview_url": preview_url,
                "updated_at": updated_at,
                "paused": paused,
                "paused_at": paused_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        mode = SiteModeStateMode(d.pop("mode"))

        search_listing = d.pop("search_listing")

        allow_paths = cast(list[str], d.pop("allow_paths"))

        retry_after_seconds = d.pop("retry_after_seconds")

        headline = d.pop("headline")

        message = d.pop("message")

        template_key = d.pop("template_key")

        accent_colour = d.pop("accent_colour")

        logo = d.pop("logo")

        def _parse_launch_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                launch_at_type_0 = datetime.datetime.fromisoformat(data)

                return launch_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        launch_at = _parse_launch_at(d.pop("launch_at"))

        layout = []
        _layout = d.pop("layout")
        for layout_item_data in _layout:
            layout_item = SiteModeStateLayoutItem(layout_item_data)

            layout.append(layout_item)

        pending = d.pop("pending")

        capture_signups = d.pop("capture_signups")

        def _parse_preview_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        preview_url = _parse_preview_url(d.pop("preview_url"))

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        paused = d.pop("paused")

        def _parse_paused_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                paused_at_type_0 = datetime.datetime.fromisoformat(data)

                return paused_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        paused_at = _parse_paused_at(d.pop("paused_at"))

        site_mode_state = cls(
            site_id=site_id,
            mode=mode,
            search_listing=search_listing,
            allow_paths=allow_paths,
            retry_after_seconds=retry_after_seconds,
            headline=headline,
            message=message,
            template_key=template_key,
            accent_colour=accent_colour,
            logo=logo,
            launch_at=launch_at,
            layout=layout,
            pending=pending,
            capture_signups=capture_signups,
            preview_url=preview_url,
            updated_at=updated_at,
            paused=paused,
            paused_at=paused_at,
        )

        return site_mode_state
