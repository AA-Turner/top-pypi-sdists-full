from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SitePanelRequest")


@_attrs_define
class SitePanelRequest:
    """What the must-use plugin tells us about itself when it asks.

    Attributes:
        locale (str | Unset): The WordPress locale of the administrator viewing the dashboard (`de_DE`, `pt_BR`).
            Resolved to one of the platform's languages; an unknown one gets English rather than an empty panel. Example:
            de_DE.
        version (str | Unset): The plugin version this site is running. ⭐ This is what makes the rollout figure real —
            it is reported by the site rather than inferred from what we pushed. Example: 1.0.0.
    """

    locale: str | Unset = UNSET
    version: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        version = self.version

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if locale is not UNSET:
            field_dict["locale"] = locale
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        locale = d.pop("locale", UNSET)

        version = d.pop("version", UNSET)

        site_panel_request = cls(
            locale=locale,
            version=version,
        )

        return site_panel_request
