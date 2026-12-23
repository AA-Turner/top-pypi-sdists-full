from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="McpConnectionUpdate")


@_attrs_define
class McpConnectionUpdate:
    """The fields that can change on a live key. Scopes and sandbox are fixed; mint a new key to change them. Every change
    is audit-logged.

        Attributes:
            name (str | Unset):
            spend_cap_minor (int | None | Unset): Per-window paid-action budget (integer minor units). Null = no cap.
            spend_window_seconds (int | Unset):
            site_ids (list[UUID] | Unset): per-site agent keys. The sites this key may act on; empty = every site in the
                org. Each must be a site of the key's org, otherwise `422`.
            dry_run (bool | Unset): dry run. Every write or paid tool returns its plan (tool, arguments, cost) and changes
                nothing; reads still run.
            expires_at (datetime.datetime | None | Unset): key expiry. After this instant the key stops working (`401`,
                message "This MCP key has expired"). Null = never expires. Must be in the future when set, otherwise `422`.
    """

    name: str | Unset = UNSET
    spend_cap_minor: int | None | Unset = UNSET
    spend_window_seconds: int | Unset = UNSET
    site_ids: list[UUID] | Unset = UNSET
    dry_run: bool | Unset = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        spend_cap_minor: int | None | Unset
        if isinstance(self.spend_cap_minor, Unset):
            spend_cap_minor = UNSET
        else:
            spend_cap_minor = self.spend_cap_minor

        spend_window_seconds = self.spend_window_seconds

        site_ids: list[str] | Unset = UNSET
        if not isinstance(self.site_ids, Unset):
            site_ids = []
            for site_ids_item_data in self.site_ids:
                site_ids_item = str(site_ids_item_data)
                site_ids.append(site_ids_item)

        dry_run = self.dry_run

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if spend_cap_minor is not UNSET:
            field_dict["spend_cap_minor"] = spend_cap_minor
        if spend_window_seconds is not UNSET:
            field_dict["spend_window_seconds"] = spend_window_seconds
        if site_ids is not UNSET:
            field_dict["site_ids"] = site_ids
        if dry_run is not UNSET:
            field_dict["dry_run"] = dry_run
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        def _parse_spend_cap_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        spend_cap_minor = _parse_spend_cap_minor(d.pop("spend_cap_minor", UNSET))

        spend_window_seconds = d.pop("spend_window_seconds", UNSET)

        _site_ids = d.pop("site_ids", UNSET)
        site_ids: list[UUID] | Unset = UNSET
        if _site_ids is not UNSET:
            site_ids = []
            for site_ids_item_data in _site_ids:
                site_ids_item = UUID(site_ids_item_data)

                site_ids.append(site_ids_item)

        dry_run = d.pop("dry_run", UNSET)

        def _parse_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        expires_at = _parse_expires_at(d.pop("expires_at", UNSET))

        mcp_connection_update = cls(
            name=name,
            spend_cap_minor=spend_cap_minor,
            spend_window_seconds=spend_window_seconds,
            site_ids=site_ids,
            dry_run=dry_run,
            expires_at=expires_at,
        )

        mcp_connection_update.additional_properties = d
        return mcp_connection_update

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
