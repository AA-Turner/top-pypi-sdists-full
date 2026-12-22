from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.word_press_fleet_site_site_mode_type_0_mode import WordPressFleetSiteSiteModeType0Mode

T = TypeVar("T", bound="WordPressFleetSiteSiteModeType0")


@_attrs_define
class WordPressFleetSiteSiteModeType0:
    """The site is showing its coming-soon or maintenance page. `null` when live.

    Attributes:
        mode (WordPressFleetSiteSiteModeType0Mode):
        since (datetime.datetime):
        paused (bool): The customer paused the site (`pauseSite`). Shown as "Paused", not "Maintenance"; `since` is when
            it was paused. Billing continues.
    """

    mode: WordPressFleetSiteSiteModeType0Mode
    since: datetime.datetime
    paused: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        since = self.since.isoformat()

        paused = self.paused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "since": since,
                "paused": paused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mode = WordPressFleetSiteSiteModeType0Mode(d.pop("mode"))

        since = datetime.datetime.fromisoformat(d.pop("since"))

        paused = d.pop("paused")

        word_press_fleet_site_site_mode_type_0 = cls(
            mode=mode,
            since=since,
            paused=paused,
        )

        word_press_fleet_site_site_mode_type_0.additional_properties = d
        return word_press_fleet_site_site_mode_type_0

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
