from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_site_connected_scopes_item import PluginSiteConnectedScopesItem

if TYPE_CHECKING:
    from ..models.plugin_site_connected_contact import PluginSiteConnectedContact


T = TypeVar("T", bound="PluginSiteConnected")


@_attrs_define
class PluginSiteConnected:
    """
    Attributes:
        connection_id (UUID):
        token (str): `zps_` + 43 URL-safe characters. Returned ONCE; the engine keeps only its SHA-256. The plugin
            stores it sealed (libsodium secretbox, ADR 0034's key scheme). Example: zps_Xk3v….
        scopes (list[PluginSiteConnectedScopesItem]):
        contact (PluginSiteConnectedContact):
    """

    connection_id: UUID
    token: str
    scopes: list[PluginSiteConnectedScopesItem]
    contact: PluginSiteConnectedContact
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        token = self.token

        scopes = []
        for scopes_item_data in self.scopes:
            scopes_item = scopes_item_data.value
            scopes.append(scopes_item)

        contact = self.contact.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "token": token,
                "scopes": scopes,
                "contact": contact,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plugin_site_connected_contact import PluginSiteConnectedContact  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        token = d.pop("token")

        scopes = []
        _scopes = d.pop("scopes")
        for scopes_item_data in _scopes:
            scopes_item = PluginSiteConnectedScopesItem(scopes_item_data)

            scopes.append(scopes_item)

        contact = PluginSiteConnectedContact.from_dict(d.pop("contact"))

        plugin_site_connected = cls(
            connection_id=connection_id,
            token=token,
            scopes=scopes,
            contact=contact,
        )

        plugin_site_connected.additional_properties = d
        return plugin_site_connected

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
