from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="RefreshWordPressSitesBody")


@_attrs_define
class RefreshWordPressSitesBody:
    """
    Attributes:
        site_ids (list[UUID]):
        check_updates (bool | Unset): P3-065 "Check for updates now": each site first asks WordPress.org for updates
            (core included, bypassing WordPress's 12-hour cache), then is collected. Debounced: a second request for the
            same sites within 60 s joins the first and starts nothing. Default: False.
    """

    site_ids: list[UUID]
    check_updates: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        site_ids = []
        for site_ids_item_data in self.site_ids:
            site_ids_item = str(site_ids_item_data)
            site_ids.append(site_ids_item)

        check_updates = self.check_updates

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_ids": site_ids,
            }
        )
        if check_updates is not UNSET:
            field_dict["check_updates"] = check_updates

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_ids = []
        _site_ids = d.pop("site_ids")
        for site_ids_item_data in _site_ids:
            site_ids_item = UUID(site_ids_item_data)

            site_ids.append(site_ids_item)

        check_updates = d.pop("check_updates", UNSET)

        refresh_word_press_sites_body = cls(
            site_ids=site_ids,
            check_updates=check_updates,
        )

        return refresh_word_press_sites_body
