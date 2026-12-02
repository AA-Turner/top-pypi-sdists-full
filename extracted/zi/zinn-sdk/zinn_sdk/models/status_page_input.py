from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.status_page_input_theme import StatusPageInputTheme
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.status_page_colours import StatusPageColours


T = TypeVar("T", bound="StatusPageInput")


@_attrs_define
class StatusPageInput:
    """
    Attributes:
        slug (str | Unset):
        title (str | Unset):
        intro (str | Unset):
        monitor_ids (list[UUID] | Unset):
        colours (StatusPageColours | Unset): Hex colours (#rrggbb). Text and background pairs need 4.5:1 contrast; brand
            needs 3:1 on the background.
        theme (StatusPageInputTheme | Unset):
        timezone (str | Unset): An IANA name such as Europe/London.
        default_locale (str | Unset): One of the 58 public locales.
        show_response_times (bool | Unset):
        published (bool | Unset):
    """

    slug: str | Unset = UNSET
    title: str | Unset = UNSET
    intro: str | Unset = UNSET
    monitor_ids: list[UUID] | Unset = UNSET
    colours: StatusPageColours | Unset = UNSET
    theme: StatusPageInputTheme | Unset = UNSET
    timezone: str | Unset = UNSET
    default_locale: str | Unset = UNSET
    show_response_times: bool | Unset = UNSET
    published: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        title = self.title

        intro = self.intro

        monitor_ids: list[str] | Unset = UNSET
        if not isinstance(self.monitor_ids, Unset):
            monitor_ids = []
            for monitor_ids_item_data in self.monitor_ids:
                monitor_ids_item = str(monitor_ids_item_data)
                monitor_ids.append(monitor_ids_item)

        colours: dict[str, Any] | Unset = UNSET
        if not isinstance(self.colours, Unset):
            colours = self.colours.to_dict()

        theme: str | Unset = UNSET
        if not isinstance(self.theme, Unset):
            theme = self.theme.value

        timezone = self.timezone

        default_locale = self.default_locale

        show_response_times = self.show_response_times

        published = self.published

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if slug is not UNSET:
            field_dict["slug"] = slug
        if title is not UNSET:
            field_dict["title"] = title
        if intro is not UNSET:
            field_dict["intro"] = intro
        if monitor_ids is not UNSET:
            field_dict["monitor_ids"] = monitor_ids
        if colours is not UNSET:
            field_dict["colours"] = colours
        if theme is not UNSET:
            field_dict["theme"] = theme
        if timezone is not UNSET:
            field_dict["timezone"] = timezone
        if default_locale is not UNSET:
            field_dict["default_locale"] = default_locale
        if show_response_times is not UNSET:
            field_dict["show_response_times"] = show_response_times
        if published is not UNSET:
            field_dict["published"] = published

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.status_page_colours import StatusPageColours  # noqa: PLC0415

        d = dict(src_dict)
        slug = d.pop("slug", UNSET)

        title = d.pop("title", UNSET)

        intro = d.pop("intro", UNSET)

        _monitor_ids = d.pop("monitor_ids", UNSET)
        monitor_ids: list[UUID] | Unset = UNSET
        if _monitor_ids is not UNSET:
            monitor_ids = []
            for monitor_ids_item_data in _monitor_ids:
                monitor_ids_item = UUID(monitor_ids_item_data)

                monitor_ids.append(monitor_ids_item)

        _colours = d.pop("colours", UNSET)
        colours: StatusPageColours | Unset
        if isinstance(_colours, Unset):
            colours = UNSET
        else:
            colours = StatusPageColours.from_dict(_colours)

        _theme = d.pop("theme", UNSET)
        theme: StatusPageInputTheme | Unset
        if isinstance(_theme, Unset):
            theme = UNSET
        else:
            theme = StatusPageInputTheme(_theme)

        timezone = d.pop("timezone", UNSET)

        default_locale = d.pop("default_locale", UNSET)

        show_response_times = d.pop("show_response_times", UNSET)

        published = d.pop("published", UNSET)

        status_page_input = cls(
            slug=slug,
            title=title,
            intro=intro,
            monitor_ids=monitor_ids,
            colours=colours,
            theme=theme,
            timezone=timezone,
            default_locale=default_locale,
            show_response_times=show_response_times,
            published=published,
        )

        status_page_input.additional_properties = d
        return status_page_input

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
