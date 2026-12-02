from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_site_connection_status import PluginSiteConnectionStatus

T = TypeVar("T", bound="PluginSiteConnection")


@_attrs_define
class PluginSiteConnection:
    """
    Attributes:
        connection_id (UUID):
        product (str):
        site_url (str):
        status (PluginSiteConnectionStatus): Always `active` on `getPluginSiteConnection` — a revoked token is a `401`.
        scopes (list[str]):
        created_at (datetime.datetime):
        last_used_at (datetime.datetime | None):
    """

    connection_id: UUID
    product: str
    site_url: str
    status: PluginSiteConnectionStatus
    scopes: list[str]
    created_at: datetime.datetime
    last_used_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        product = self.product

        site_url = self.site_url

        status = self.status.value

        scopes = self.scopes

        created_at = self.created_at.isoformat()

        last_used_at: None | str
        if isinstance(self.last_used_at, datetime.datetime):
            last_used_at = self.last_used_at.isoformat()
        else:
            last_used_at = self.last_used_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "product": product,
                "site_url": site_url,
                "status": status,
                "scopes": scopes,
                "created_at": created_at,
                "last_used_at": last_used_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        product = d.pop("product")

        site_url = d.pop("site_url")

        status = PluginSiteConnectionStatus(d.pop("status"))

        scopes = cast(list[str], d.pop("scopes"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_last_used_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_used_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_used_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_used_at = _parse_last_used_at(d.pop("last_used_at"))

        plugin_site_connection = cls(
            connection_id=connection_id,
            product=product,
            site_url=site_url,
            status=status,
            scopes=scopes,
            created_at=created_at,
            last_used_at=last_used_at,
        )

        plugin_site_connection.additional_properties = d
        return plugin_site_connection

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
