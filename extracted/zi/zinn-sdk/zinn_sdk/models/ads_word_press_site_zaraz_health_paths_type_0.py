from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_word_press_path_health import AdsWordPressPathHealth


T = TypeVar("T", bound="AdsWordPressSiteZarazHealthPathsType0")


@_attrs_define
class AdsWordPressSiteZarazHealthPathsType0:
    """
    Attributes:
        window_start (datetime.date):
        window_end (datetime.date):
        browser (AdsWordPressPathHealth): One delivery path of a Zaraz-mode site (WPPAID); `short` when more than 10% of
            at least 5 expected went missing.
        server (AdsWordPressPathHealth): One delivery path of a Zaraz-mode site (WPPAID); `short` when more than 10% of
            at least 5 expected went missing.
    """

    window_start: datetime.date
    window_end: datetime.date
    browser: AdsWordPressPathHealth
    server: AdsWordPressPathHealth
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        window_start = self.window_start.isoformat()

        window_end = self.window_end.isoformat()

        browser = self.browser.to_dict()

        server = self.server.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "window_start": window_start,
                "window_end": window_end,
                "browser": browser,
                "server": server,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_word_press_path_health import AdsWordPressPathHealth  # noqa: PLC0415

        d = dict(src_dict)
        window_start = datetime.date.fromisoformat(d.pop("window_start"))

        window_end = datetime.date.fromisoformat(d.pop("window_end"))

        browser = AdsWordPressPathHealth.from_dict(d.pop("browser"))

        server = AdsWordPressPathHealth.from_dict(d.pop("server"))

        ads_word_press_site_zaraz_health_paths_type_0 = cls(
            window_start=window_start,
            window_end=window_end,
            browser=browser,
            server=server,
        )

        ads_word_press_site_zaraz_health_paths_type_0.additional_properties = d
        return ads_word_press_site_zaraz_health_paths_type_0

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
