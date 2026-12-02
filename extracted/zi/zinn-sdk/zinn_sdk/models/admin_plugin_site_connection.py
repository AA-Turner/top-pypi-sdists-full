from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_plugin_site_connection_revoked_by_type_1 import AdminPluginSiteConnectionRevokedByType1
from ..models.admin_plugin_site_connection_revoked_by_type_2_type_1 import AdminPluginSiteConnectionRevokedByType2Type1
from ..models.admin_plugin_site_connection_revoked_by_type_3_type_1 import AdminPluginSiteConnectionRevokedByType3Type1
from ..models.plugin_site_connection_status import PluginSiteConnectionStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_plugin_site_connection_contact import AdminPluginSiteConnectionContact


T = TypeVar("T", bound="AdminPluginSiteConnection")


@_attrs_define
class AdminPluginSiteConnection:
    """
    Attributes:
        connection_id (UUID):
        product (str):
        site_url (str):
        status (PluginSiteConnectionStatus): Always `active` on `getPluginSiteConnection` — a revoked token is a `401`.
        scopes (list[str]):
        created_at (datetime.datetime):
        last_used_at (datetime.datetime | None):
        contact (AdminPluginSiteConnectionContact):
        revoked_at (datetime.datetime | None):
        revoked_by (AdminPluginSiteConnectionRevokedByType1 | AdminPluginSiteConnectionRevokedByType2Type1 |
            AdminPluginSiteConnectionRevokedByType3Type1 | None):
        site_name (str | Unset):
        plugin_version (str | Unset):
        wp_version (str | Unset):
        php_version (str | Unset):
    """

    connection_id: UUID
    product: str
    site_url: str
    status: PluginSiteConnectionStatus
    scopes: list[str]
    created_at: datetime.datetime
    last_used_at: datetime.datetime | None
    contact: AdminPluginSiteConnectionContact
    revoked_at: datetime.datetime | None
    revoked_by: (
        AdminPluginSiteConnectionRevokedByType1
        | AdminPluginSiteConnectionRevokedByType2Type1
        | AdminPluginSiteConnectionRevokedByType3Type1
        | None
    )
    site_name: str | Unset = UNSET
    plugin_version: str | Unset = UNSET
    wp_version: str | Unset = UNSET
    php_version: str | Unset = UNSET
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

        contact = self.contact.to_dict()

        revoked_at: None | str
        if isinstance(self.revoked_at, datetime.datetime):
            revoked_at = self.revoked_at.isoformat()
        else:
            revoked_at = self.revoked_at

        revoked_by: None | str
        if isinstance(self.revoked_by, AdminPluginSiteConnectionRevokedByType1):
            revoked_by = self.revoked_by.value
        elif isinstance(self.revoked_by, AdminPluginSiteConnectionRevokedByType2Type1):
            revoked_by = self.revoked_by.value
        elif isinstance(self.revoked_by, AdminPluginSiteConnectionRevokedByType3Type1):
            revoked_by = self.revoked_by.value
        else:
            revoked_by = self.revoked_by

        site_name = self.site_name

        plugin_version = self.plugin_version

        wp_version = self.wp_version

        php_version = self.php_version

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
                "contact": contact,
                "revoked_at": revoked_at,
                "revoked_by": revoked_by,
            }
        )
        if site_name is not UNSET:
            field_dict["site_name"] = site_name
        if plugin_version is not UNSET:
            field_dict["plugin_version"] = plugin_version
        if wp_version is not UNSET:
            field_dict["wp_version"] = wp_version
        if php_version is not UNSET:
            field_dict["php_version"] = php_version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_plugin_site_connection_contact import AdminPluginSiteConnectionContact  # noqa: PLC0415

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

        contact = AdminPluginSiteConnectionContact.from_dict(d.pop("contact"))

        def _parse_revoked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_at_type_0 = datetime.datetime.fromisoformat(data)

                return revoked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        revoked_at = _parse_revoked_at(d.pop("revoked_at"))

        def _parse_revoked_by(
            data: object,
        ) -> (
            AdminPluginSiteConnectionRevokedByType1
            | AdminPluginSiteConnectionRevokedByType2Type1
            | AdminPluginSiteConnectionRevokedByType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_by_type_1 = AdminPluginSiteConnectionRevokedByType1(data)

                return revoked_by_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_by_type_2_type_1 = AdminPluginSiteConnectionRevokedByType2Type1(data)

                return revoked_by_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_by_type_3_type_1 = AdminPluginSiteConnectionRevokedByType3Type1(data)

                return revoked_by_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                AdminPluginSiteConnectionRevokedByType1
                | AdminPluginSiteConnectionRevokedByType2Type1
                | AdminPluginSiteConnectionRevokedByType3Type1
                | None,
                data,
            )

        revoked_by = _parse_revoked_by(d.pop("revoked_by"))

        site_name = d.pop("site_name", UNSET)

        plugin_version = d.pop("plugin_version", UNSET)

        wp_version = d.pop("wp_version", UNSET)

        php_version = d.pop("php_version", UNSET)

        admin_plugin_site_connection = cls(
            connection_id=connection_id,
            product=product,
            site_url=site_url,
            status=status,
            scopes=scopes,
            created_at=created_at,
            last_used_at=last_used_at,
            contact=contact,
            revoked_at=revoked_at,
            revoked_by=revoked_by,
            site_name=site_name,
            plugin_version=plugin_version,
            wp_version=wp_version,
            php_version=php_version,
        )

        admin_plugin_site_connection.additional_properties = d
        return admin_plugin_site_connection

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
