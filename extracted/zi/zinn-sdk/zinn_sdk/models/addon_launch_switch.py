from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="AddonLaunchSwitch")


@_attrs_define
class AddonLaunchSwitch:
    """
    Attributes:
        code (str):  Example: extra_database.
        name (str): The add-on's catalogue name in the reader's language (`?locale=`, else `Accept-Language`; English
            when no translation is served). A behaviour switch with no add-on behind it carries its code here; the console
            names it.
        enabled (bool): On sale to everyone. Off = only the pilot organisations are offered it.
        pilot_org_ids (list[UUID]):
        changed_by (str):
        changed_at (datetime.datetime | None):
    """

    code: str
    name: str
    enabled: bool
    pilot_org_ids: list[UUID]
    changed_by: str
    changed_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        enabled = self.enabled

        pilot_org_ids = []
        for pilot_org_ids_item_data in self.pilot_org_ids:
            pilot_org_ids_item = str(pilot_org_ids_item_data)
            pilot_org_ids.append(pilot_org_ids_item)

        changed_by = self.changed_by

        changed_at: None | str
        if isinstance(self.changed_at, datetime.datetime):
            changed_at = self.changed_at.isoformat()
        else:
            changed_at = self.changed_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "name": name,
                "enabled": enabled,
                "pilot_org_ids": pilot_org_ids,
                "changed_by": changed_by,
                "changed_at": changed_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        enabled = d.pop("enabled")

        pilot_org_ids = []
        _pilot_org_ids = d.pop("pilot_org_ids")
        for pilot_org_ids_item_data in _pilot_org_ids:
            pilot_org_ids_item = UUID(pilot_org_ids_item_data)

            pilot_org_ids.append(pilot_org_ids_item)

        changed_by = d.pop("changed_by")

        def _parse_changed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        changed_at = _parse_changed_at(d.pop("changed_at"))

        addon_launch_switch = cls(
            code=code,
            name=name,
            enabled=enabled,
            pilot_org_ids=pilot_org_ids,
            changed_by=changed_by,
            changed_at=changed_at,
        )

        return addon_launch_switch
