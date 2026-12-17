from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.set_site_mode_request_layout_item import SetSiteModeRequestLayoutItem
from ..models.set_site_mode_request_mode import SetSiteModeRequestMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="SetSiteModeRequest")


@_attrs_define
class SetSiteModeRequest:
    """
    Attributes:
        mode (SetSiteModeRequestMode):
        search_listing (bool | Unset):  Default: False.
        allow_paths (list[str] | Unset):
        retry_after_seconds (int | Unset):  Default: 3600.
        headline (str | Unset):
        message (str | Unset):
        template_key (str | Unset): A key from `listSiteModeTemplates`; empty keeps the site's own seeded look. An
            unknown key is a 422.
        accent_colour (str | Unset): The customer's own accent colour (`#rrggbb`, or the short `#rgb`, stored as
            `#rrggbb`), light and dark; empty keeps the design's. Anything else is a 422.
        logo (str | Unset): The customer's logo as an inline `data:image/(png|jpeg|webp|gif);base64,` URI, at most 96 KB
            decoded (the page makes no outside request). SVG and mismatched bytes are a 422. Empty = no logo.
        launch_at (datetime.datetime | None | Unset): Coming soon only. The page shows a live countdown to this time
            (within two years); a 422 on maintenance.
        layout (list[SetSiteModeRequestLayoutItem] | Unset): The order of the page's blocks, top to bottom; empty (the
            design's own order) or each of logo, headline, message, countdown and signup exactly once. A block with nothing
            to show is not drawn. Anything else is a 400.
        capture_signups (bool | Unset): Coming soon only: show an e-mail sign-up form on the page. A visitor's address
            is stored for your own list only when they tick the consent box (never ticked for them). Read the list with
            `listSiteModeSignups`; false turns the form off at once and keeps the list. Default: False.
    """

    mode: SetSiteModeRequestMode
    search_listing: bool | Unset = False
    allow_paths: list[str] | Unset = UNSET
    retry_after_seconds: int | Unset = 3600
    headline: str | Unset = UNSET
    message: str | Unset = UNSET
    template_key: str | Unset = UNSET
    accent_colour: str | Unset = UNSET
    logo: str | Unset = UNSET
    launch_at: datetime.datetime | None | Unset = UNSET
    layout: list[SetSiteModeRequestLayoutItem] | Unset = UNSET
    capture_signups: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        search_listing = self.search_listing

        allow_paths: list[str] | Unset = UNSET
        if not isinstance(self.allow_paths, Unset):
            allow_paths = self.allow_paths

        retry_after_seconds = self.retry_after_seconds

        headline = self.headline

        message = self.message

        template_key = self.template_key

        accent_colour = self.accent_colour

        logo = self.logo

        launch_at: None | str | Unset
        if isinstance(self.launch_at, Unset):
            launch_at = UNSET
        elif isinstance(self.launch_at, datetime.datetime):
            launch_at = self.launch_at.isoformat()
        else:
            launch_at = self.launch_at

        layout: list[str] | Unset = UNSET
        if not isinstance(self.layout, Unset):
            layout = []
            for layout_item_data in self.layout:
                layout_item = layout_item_data.value
                layout.append(layout_item)

        capture_signups = self.capture_signups

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "mode": mode,
            }
        )
        if search_listing is not UNSET:
            field_dict["search_listing"] = search_listing
        if allow_paths is not UNSET:
            field_dict["allow_paths"] = allow_paths
        if retry_after_seconds is not UNSET:
            field_dict["retry_after_seconds"] = retry_after_seconds
        if headline is not UNSET:
            field_dict["headline"] = headline
        if message is not UNSET:
            field_dict["message"] = message
        if template_key is not UNSET:
            field_dict["template_key"] = template_key
        if accent_colour is not UNSET:
            field_dict["accent_colour"] = accent_colour
        if logo is not UNSET:
            field_dict["logo"] = logo
        if launch_at is not UNSET:
            field_dict["launch_at"] = launch_at
        if layout is not UNSET:
            field_dict["layout"] = layout
        if capture_signups is not UNSET:
            field_dict["capture_signups"] = capture_signups

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mode = SetSiteModeRequestMode(d.pop("mode"))

        search_listing = d.pop("search_listing", UNSET)

        allow_paths = cast(list[str], d.pop("allow_paths", UNSET))

        retry_after_seconds = d.pop("retry_after_seconds", UNSET)

        headline = d.pop("headline", UNSET)

        message = d.pop("message", UNSET)

        template_key = d.pop("template_key", UNSET)

        accent_colour = d.pop("accent_colour", UNSET)

        logo = d.pop("logo", UNSET)

        def _parse_launch_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                launch_at_type_0 = datetime.datetime.fromisoformat(data)

                return launch_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        launch_at = _parse_launch_at(d.pop("launch_at", UNSET))

        _layout = d.pop("layout", UNSET)
        layout: list[SetSiteModeRequestLayoutItem] | Unset = UNSET
        if _layout is not UNSET:
            layout = []
            for layout_item_data in _layout:
                layout_item = SetSiteModeRequestLayoutItem(layout_item_data)

                layout.append(layout_item)

        capture_signups = d.pop("capture_signups", UNSET)

        set_site_mode_request = cls(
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
            capture_signups=capture_signups,
        )

        return set_site_mode_request
