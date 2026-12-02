from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_bot_throttle_active import SiteBotThrottleActive


T = TypeVar("T", bound="SiteBotThrottle")


@_attrs_define
class SiteBotThrottle:
    """
    Attributes:
        site_id (UUID):
        enabled (bool): The customer's stored preference.
        protection_active (bool): Whether the guard protects this site at all. False = the preference is saved and takes
            effect if the site is later included, but nothing protects the site now.
        active (None | SiteBotThrottleActive):
        links (list[str]): The link shapes covered, e.g. `?add-to-cart=`.
        updated_by (str): Who last changed the switch; empty if never.
        updated_at (datetime.datetime | None):
    """

    site_id: UUID
    enabled: bool
    protection_active: bool
    active: None | SiteBotThrottleActive
    links: list[str]
    updated_by: str
    updated_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_bot_throttle_active import SiteBotThrottleActive  # noqa: PLC0415

        site_id = str(self.site_id)

        enabled = self.enabled

        protection_active = self.protection_active

        active: dict[str, Any] | None
        if isinstance(self.active, SiteBotThrottleActive):
            active = self.active.to_dict()
        else:
            active = self.active

        links = self.links

        updated_by = self.updated_by

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "enabled": enabled,
                "protection_active": protection_active,
                "active": active,
                "links": links,
                "updated_by": updated_by,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_bot_throttle_active import SiteBotThrottleActive  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        enabled = d.pop("enabled")

        protection_active = d.pop("protection_active")

        def _parse_active(data: object) -> None | SiteBotThrottleActive:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                active_type_0 = SiteBotThrottleActive.from_dict(data)

                return active_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteBotThrottleActive, data)

        active = _parse_active(d.pop("active"))

        links = cast(list[str], d.pop("links"))

        updated_by = d.pop("updated_by")

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        site_bot_throttle = cls(
            site_id=site_id,
            enabled=enabled,
            protection_active=protection_active,
            active=active,
            links=links,
            updated_by=updated_by,
            updated_at=updated_at,
        )

        site_bot_throttle.additional_properties = d
        return site_bot_throttle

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
