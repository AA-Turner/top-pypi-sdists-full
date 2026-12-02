from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_plugin_update_hold_scope import SitePluginUpdateHoldScope
from ..models.site_plugin_update_hold_state import SitePluginUpdateHoldState
from ..types import UNSET, Unset

T = TypeVar("T", bound="SitePluginUpdateHold")


@_attrs_define
class SitePluginUpdateHold:
    """
    Attributes:
        id (UUID):
        scope (SitePluginUpdateHoldScope): `fleet` = held on every site (released by our team only).
        plugin (str):
        version (str): The version that broke a site; `*` = every version.
        previous_version (str):
        state (SitePluginUpdateHoldState):
        created_at (datetime.datetime):
        released_at (datetime.datetime | None | Unset):
    """

    id: UUID
    scope: SitePluginUpdateHoldScope
    plugin: str
    version: str
    previous_version: str
    state: SitePluginUpdateHoldState
    created_at: datetime.datetime
    released_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        scope = self.scope.value

        plugin = self.plugin

        version = self.version

        previous_version = self.previous_version

        state = self.state.value

        created_at = self.created_at.isoformat()

        released_at: None | str | Unset
        if isinstance(self.released_at, Unset):
            released_at = UNSET
        elif isinstance(self.released_at, datetime.datetime):
            released_at = self.released_at.isoformat()
        else:
            released_at = self.released_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "scope": scope,
                "plugin": plugin,
                "version": version,
                "previous_version": previous_version,
                "state": state,
                "created_at": created_at,
            }
        )
        if released_at is not UNSET:
            field_dict["released_at"] = released_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        scope = SitePluginUpdateHoldScope(d.pop("scope"))

        plugin = d.pop("plugin")

        version = d.pop("version")

        previous_version = d.pop("previous_version")

        state = SitePluginUpdateHoldState(d.pop("state"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_released_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                released_at_type_0 = datetime.datetime.fromisoformat(data)

                return released_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        released_at = _parse_released_at(d.pop("released_at", UNSET))

        site_plugin_update_hold = cls(
            id=id,
            scope=scope,
            plugin=plugin,
            version=version,
            previous_version=previous_version,
            state=state,
            created_at=created_at,
            released_at=released_at,
        )

        site_plugin_update_hold.additional_properties = d
        return site_plugin_update_hold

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
