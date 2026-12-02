from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteWordPressMaintenance")


@_attrs_define
class SiteWordPressMaintenance:
    """Whether the site is showing WordPress's maintenance page. ⛔ Always read from the site, never from our record of what
    we last set — WordPress sets this flag itself during a core update.

        Attributes:
            enabled (bool): True when visitors are seeing the maintenance page.
    """

    enabled: bool

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        site_word_press_maintenance = cls(
            enabled=enabled,
        )

        return site_word_press_maintenance
