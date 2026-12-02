from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.store_connection_status import StoreConnectionStatus

T = TypeVar("T", bound="StoreConnectStatus")


@_attrs_define
class StoreConnectStatus:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        status (StoreConnectionStatus):
        site_host (str):
        site_url (str):
        integrations (list[str]):
        languages (list[str]): The languages the store sells in, default first (docs/1297 §12.2): the template languages
            on offer.
        plugin_version (str):
        wp_version (str):
        token_hint (str): The token's last four characters.
        connected_by (str):
        connected_at (datetime.datetime):
        last_seen_at (datetime.datetime | None):
        campaigns_open (bool): Zinn® Campaigns is open for this org.
        whatsapp_number (None | str): The store's OWN WhatsApp number (E.164), connected through Embedded Signup, for
            the plugin's "message us on WhatsApp" button and the PBS `zinn_ou.whatsapp_link` source. Never the Zinn®
            platform's own number. `null` = no number connected; the plugin hides the button instead of showing a broken
            link (docs/1297 §15.1).
    """

    id: UUID
    org_id: UUID
    status: StoreConnectionStatus
    site_host: str
    site_url: str
    integrations: list[str]
    languages: list[str]
    plugin_version: str
    wp_version: str
    token_hint: str
    connected_by: str
    connected_at: datetime.datetime
    last_seen_at: datetime.datetime | None
    campaigns_open: bool
    whatsapp_number: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        status = self.status.value

        site_host = self.site_host

        site_url = self.site_url

        integrations = self.integrations

        languages = self.languages

        plugin_version = self.plugin_version

        wp_version = self.wp_version

        token_hint = self.token_hint

        connected_by = self.connected_by

        connected_at = self.connected_at.isoformat()

        last_seen_at: None | str
        if isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        campaigns_open = self.campaigns_open

        whatsapp_number: None | str
        whatsapp_number = self.whatsapp_number

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "status": status,
                "site_host": site_host,
                "site_url": site_url,
                "integrations": integrations,
                "languages": languages,
                "plugin_version": plugin_version,
                "wp_version": wp_version,
                "token_hint": token_hint,
                "connected_by": connected_by,
                "connected_at": connected_at,
                "last_seen_at": last_seen_at,
                "campaigns_open": campaigns_open,
                "whatsapp_number": whatsapp_number,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        status = StoreConnectionStatus(d.pop("status"))

        site_host = d.pop("site_host")

        site_url = d.pop("site_url")

        integrations = cast(list[str], d.pop("integrations"))

        languages = cast(list[str], d.pop("languages"))

        plugin_version = d.pop("plugin_version")

        wp_version = d.pop("wp_version")

        token_hint = d.pop("token_hint")

        connected_by = d.pop("connected_by")

        connected_at = datetime.datetime.fromisoformat(d.pop("connected_at"))

        def _parse_last_seen_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at"))

        campaigns_open = d.pop("campaigns_open")

        def _parse_whatsapp_number(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        whatsapp_number = _parse_whatsapp_number(d.pop("whatsapp_number"))

        store_connect_status = cls(
            id=id,
            org_id=org_id,
            status=status,
            site_host=site_host,
            site_url=site_url,
            integrations=integrations,
            languages=languages,
            plugin_version=plugin_version,
            wp_version=wp_version,
            token_hint=token_hint,
            connected_by=connected_by,
            connected_at=connected_at,
            last_seen_at=last_seen_at,
            campaigns_open=campaigns_open,
            whatsapp_number=whatsapp_number,
        )

        store_connect_status.additional_properties = d
        return store_connect_status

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
