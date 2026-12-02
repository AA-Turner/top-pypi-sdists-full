from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminRunOwnPluginUpdatesBody")


@_attrs_define
class AdminRunOwnPluginUpdatesBody:
    """
    Attributes:
        site_ids (list[UUID] | Unset):
    """

    site_ids: list[UUID] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        site_ids: list[str] | Unset = UNSET
        if not isinstance(self.site_ids, Unset):
            site_ids = []
            for site_ids_item_data in self.site_ids:
                site_ids_item = str(site_ids_item_data)
                site_ids.append(site_ids_item)

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if site_ids is not UNSET:
            field_dict["site_ids"] = site_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _site_ids = d.pop("site_ids", UNSET)
        site_ids: list[UUID] | Unset = UNSET
        if _site_ids is not UNSET:
            site_ids = []
            for site_ids_item_data in _site_ids:
                site_ids_item = UUID(site_ids_item_data)

                site_ids.append(site_ids_item)

        admin_run_own_plugin_updates_body = cls(
            site_ids=site_ids,
        )

        return admin_run_own_plugin_updates_body
