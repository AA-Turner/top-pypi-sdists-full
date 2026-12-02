from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SetAddonSwitchBody")


@_attrs_define
class SetAddonSwitchBody:
    """
    Attributes:
        enabled (bool | Unset):
        pilot_org_ids (list[UUID] | Unset):
    """

    enabled: bool | Unset = UNSET
    pilot_org_ids: list[UUID] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        pilot_org_ids: list[str] | Unset = UNSET
        if not isinstance(self.pilot_org_ids, Unset):
            pilot_org_ids = []
            for pilot_org_ids_item_data in self.pilot_org_ids:
                pilot_org_ids_item = str(pilot_org_ids_item_data)
                pilot_org_ids.append(pilot_org_ids_item)

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if pilot_org_ids is not UNSET:
            field_dict["pilot_org_ids"] = pilot_org_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        _pilot_org_ids = d.pop("pilot_org_ids", UNSET)
        pilot_org_ids: list[UUID] | Unset = UNSET
        if _pilot_org_ids is not UNSET:
            pilot_org_ids = []
            for pilot_org_ids_item_data in _pilot_org_ids:
                pilot_org_ids_item = UUID(pilot_org_ids_item_data)

                pilot_org_ids.append(pilot_org_ids_item)

        set_addon_switch_body = cls(
            enabled=enabled,
            pilot_org_ids=pilot_org_ids,
        )

        return set_addon_switch_body
