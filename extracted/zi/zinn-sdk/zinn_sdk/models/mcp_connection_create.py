from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.mcp_client import McpClient
from ..types import UNSET, Unset

T = TypeVar("T", bound="McpConnectionCreate")


@_attrs_define
class McpConnectionCreate:
    """
    Attributes:
        name (str):  Example: My Claude Code.
        scopes (list[str]): RBAC permission keys to grant the token. Each must be a permission the caller holds in the
            target org (a connection can never out-scope its creator); an unheld scope is a `403`, an unknown one a `422`.
            Example: ['sites.view', 'domains.dns.manage', 'sites.cache.purge'].
        client (McpClient | Unset): The AI client a connection is for (informational).
        sandbox (bool | Unset):  Default: False.
        org_id (None | Unset | UUID): The org the connection belongs to. Defaults to the caller's sole managed org.
        spend_cap_minor (int | None | Unset): Optional per-window paid-action budget (integer minor units). Null = no
            cap.
        spend_currency (str | Unset): ISO 4217 currency code (money is minor units + this code). Example: USD.
        spend_window_seconds (int | Unset):  Default: 86400.
        site_ids (list[UUID] | Unset): per-site agent keys. The sites this key may act on; empty = every site in the
            org. Each must be a site of the key's org, otherwise `422`.
        dry_run (bool | Unset): dry run. Every write or paid tool returns its plan (tool, arguments, cost) and changes
            nothing; reads still run. Default: False.
        expires_at (datetime.datetime | None | Unset): key expiry. After this instant the key stops working (`401`,
            message "This MCP key has expired"). Null = never expires. Must be in the future when set, otherwise `422`.
    """

    name: str
    scopes: list[str]
    client: McpClient | Unset = UNSET
    sandbox: bool | Unset = False
    org_id: None | Unset | UUID = UNSET
    spend_cap_minor: int | None | Unset = UNSET
    spend_currency: str | Unset = UNSET
    spend_window_seconds: int | Unset = 86400
    site_ids: list[UUID] | Unset = UNSET
    dry_run: bool | Unset = False
    expires_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        scopes = self.scopes

        client: str | Unset = UNSET
        if not isinstance(self.client, Unset):
            client = self.client.value

        sandbox = self.sandbox

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        spend_cap_minor: int | None | Unset
        if isinstance(self.spend_cap_minor, Unset):
            spend_cap_minor = UNSET
        else:
            spend_cap_minor = self.spend_cap_minor

        spend_currency = self.spend_currency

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
        field_dict.update(
            {
                "name": name,
                "scopes": scopes,
            }
        )
        if client is not UNSET:
            field_dict["client"] = client
        if sandbox is not UNSET:
            field_dict["sandbox"] = sandbox
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if spend_cap_minor is not UNSET:
            field_dict["spend_cap_minor"] = spend_cap_minor
        if spend_currency is not UNSET:
            field_dict["spend_currency"] = spend_currency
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
        name = d.pop("name")

        scopes = cast(list[str], d.pop("scopes"))

        _client = d.pop("client", UNSET)
        client: McpClient | Unset
        if isinstance(_client, Unset):
            client = UNSET
        else:
            client = McpClient(_client)

        sandbox = d.pop("sandbox", UNSET)

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        def _parse_spend_cap_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        spend_cap_minor = _parse_spend_cap_minor(d.pop("spend_cap_minor", UNSET))

        spend_currency = d.pop("spend_currency", UNSET)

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

        mcp_connection_create = cls(
            name=name,
            scopes=scopes,
            client=client,
            sandbox=sandbox,
            org_id=org_id,
            spend_cap_minor=spend_cap_minor,
            spend_currency=spend_currency,
            spend_window_seconds=spend_window_seconds,
            site_ids=site_ids,
            dry_run=dry_run,
            expires_at=expires_at,
        )

        mcp_connection_create.additional_properties = d
        return mcp_connection_create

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
