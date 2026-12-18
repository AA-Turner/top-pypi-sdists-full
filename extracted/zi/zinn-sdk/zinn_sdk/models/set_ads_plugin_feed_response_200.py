from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_plugin_feed_roles_item import AdsPluginFeedRolesItem


T = TypeVar("T", bound="SetAdsPluginFeedResponse200")


@_attrs_define
class SetAdsPluginFeedResponse200:
    """
    Attributes:
        connection_id (UUID):
        platform (str):
        enabled (bool):
        checked_at (datetime.datetime | None): When the tracking step last read the account for the feed.
        change_id (None | UUID): The create waiting in the change queue, if any.
        window_days (int):
        roles (list[AdsPluginFeedRolesItem]):
        run_started (bool):
    """

    connection_id: UUID
    platform: str
    enabled: bool
    checked_at: datetime.datetime | None
    change_id: None | UUID
    window_days: int
    roles: list[AdsPluginFeedRolesItem]
    run_started: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        platform = self.platform

        enabled = self.enabled

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        change_id: None | str
        if isinstance(self.change_id, UUID):
            change_id = str(self.change_id)
        else:
            change_id = self.change_id

        window_days = self.window_days

        roles = []
        for roles_item_data in self.roles:
            roles_item = roles_item_data.to_dict()
            roles.append(roles_item)

        run_started = self.run_started

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "platform": platform,
                "enabled": enabled,
                "checked_at": checked_at,
                "change_id": change_id,
                "window_days": window_days,
                "roles": roles,
                "run_started": run_started,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_plugin_feed_roles_item import AdsPluginFeedRolesItem  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        platform = d.pop("platform")

        enabled = d.pop("enabled")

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

        def _parse_change_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                change_id_type_0 = UUID(data)

                return change_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        change_id = _parse_change_id(d.pop("change_id"))

        window_days = d.pop("window_days")

        roles = []
        _roles = d.pop("roles")
        for roles_item_data in _roles:
            roles_item = AdsPluginFeedRolesItem.from_dict(roles_item_data)

            roles.append(roles_item)

        run_started = d.pop("run_started")

        set_ads_plugin_feed_response_200 = cls(
            connection_id=connection_id,
            platform=platform,
            enabled=enabled,
            checked_at=checked_at,
            change_id=change_id,
            window_days=window_days,
            roles=roles,
            run_started=run_started,
        )

        set_ads_plugin_feed_response_200.additional_properties = d
        return set_ads_plugin_feed_response_200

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
