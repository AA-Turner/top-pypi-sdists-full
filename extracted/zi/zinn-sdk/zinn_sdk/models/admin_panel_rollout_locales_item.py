from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminPanelRolloutLocalesItem")


@_attrs_define
class AdminPanelRolloutLocalesItem:
    """
    Attributes:
        locale (str):
        sites (int):
    """

    locale: str
    sites: int

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        sites = self.sites

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "locale": locale,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        locale = d.pop("locale")

        sites = d.pop("sites")

        admin_panel_rollout_locales_item = cls(
            locale=locale,
            sites=sites,
        )

        return admin_panel_rollout_locales_item
