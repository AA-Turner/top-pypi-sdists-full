from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteStackState")


@_attrs_define
class SiteStackState:
    """What the site's SERVER actually has, read back from it — never what was requested. The fields above this one are
    desired state: both cache flags default to true, so a surface that renders them as fact agrees with itself whatever
    the server is running. That is exactly how a live site came to show "full-page cache: on, object cache: on" with
    neither installed.

        Attributes:
            lscache_active (bool): The LiteSpeed Cache plugin was active on the server at `checked_at`.
            object_cache_connected (bool): `wp cache type` answered `Redis` at `checked_at` — i.e. the object-cache drop-in
                is installed and connected, not merely requested.
            plugins_active (list[str]): Every plugin the server reported as active.
            checked_at (datetime.datetime | None): When the server was last asked. `null` means NEVER ASKED, which is a
                third state and must not be rendered as "off" — "we have not checked" and "it is not there" are different facts.
            notes (list[str]): Operator-facing reasons a requested item could not be delivered (a withdrawn plugin slug, a
                server with no Redis credential). Non-empty is not a failure.
    """

    lscache_active: bool
    object_cache_connected: bool
    plugins_active: list[str]
    checked_at: datetime.datetime | None
    notes: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        lscache_active = self.lscache_active

        object_cache_connected = self.object_cache_connected

        plugins_active = self.plugins_active

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "lscache_active": lscache_active,
                "object_cache_connected": object_cache_connected,
                "plugins_active": plugins_active,
                "checked_at": checked_at,
                "notes": notes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        lscache_active = d.pop("lscache_active")

        object_cache_connected = d.pop("object_cache_connected")

        plugins_active = cast(list[str], d.pop("plugins_active"))

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        notes = cast(list[str], d.pop("notes"))

        site_stack_state = cls(
            lscache_active=lscache_active,
            object_cache_connected=object_cache_connected,
            plugins_active=plugins_active,
            checked_at=checked_at,
            notes=notes,
        )

        site_stack_state.additional_properties = d
        return site_stack_state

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
