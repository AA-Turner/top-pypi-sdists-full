from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_mode_preview_request_layout_item import SiteModePreviewRequestLayoutItem
from ..models.site_mode_preview_request_mode import SiteModePreviewRequestMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteModePreviewRequest")


@_attrs_define
class SiteModePreviewRequest:
    """The site-mode form's current values, rendered without saving (`renderSiteModePreview`).

    Attributes:
        mode (SiteModePreviewRequestMode):
        locale (str | Unset):  Default: 'en'.
        search_listing (bool | Unset):  Default: False.
        allow_paths (list[str] | Unset):
        retry_after_seconds (int | Unset):  Default: 3600.
        headline (str | Unset):
        message (str | Unset):
        template_key (str | Unset):
        accent_colour (str | Unset):
        logo (str | Unset):
        launch_at (datetime.datetime | None | Unset):
        layout (list[SiteModePreviewRequestLayoutItem] | Unset):
    """

    mode: SiteModePreviewRequestMode
    locale: str | Unset = "en"
    search_listing: bool | Unset = False
    allow_paths: list[str] | Unset = UNSET
    retry_after_seconds: int | Unset = 3600
    headline: str | Unset = UNSET
    message: str | Unset = UNSET
    template_key: str | Unset = UNSET
    accent_colour: str | Unset = UNSET
    logo: str | Unset = UNSET
    launch_at: datetime.datetime | None | Unset = UNSET
    layout: list[SiteModePreviewRequestLayoutItem] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        locale = self.locale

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

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "mode": mode,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale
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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mode = SiteModePreviewRequestMode(d.pop("mode"))

        locale = d.pop("locale", UNSET)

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
        layout: list[SiteModePreviewRequestLayoutItem] | Unset = UNSET
        if _layout is not UNSET:
            layout = []
            for layout_item_data in _layout:
                layout_item = SiteModePreviewRequestLayoutItem(layout_item_data)

                layout.append(layout_item)

        site_mode_preview_request = cls(
            mode=mode,
            locale=locale,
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
        )

        return site_mode_preview_request
