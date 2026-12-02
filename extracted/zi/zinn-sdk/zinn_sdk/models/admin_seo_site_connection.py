from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_site_connection_method import SeoSiteConnectionMethod
from ..models.seo_site_connection_revoked_by_type_1 import SeoSiteConnectionRevokedByType1
from ..models.seo_site_connection_revoked_by_type_2_type_1 import SeoSiteConnectionRevokedByType2Type1
from ..models.seo_site_connection_revoked_by_type_3_type_1 import SeoSiteConnectionRevokedByType3Type1
from ..models.seo_site_connection_status import SeoSiteConnectionStatus

if TYPE_CHECKING:
    from ..models.seo_connection_org import SeoConnectionOrg


T = TypeVar("T", bound="AdminSeoSiteConnection")


@_attrs_define
class AdminSeoSiteConnection:
    """
    Attributes:
        connection_id (UUID):
        org_id (UUID):
        site_url (str):
        site_uuid (str):
        status (SeoSiteConnectionStatus):
        scopes (list[str]):
        method (SeoSiteConnectionMethod):
        token_hint (str): The first eight characters after `zsc_`.
        plugin_version (str):
        created_at (datetime.datetime):
        last_used_at (datetime.datetime | None):
        revoked_at (datetime.datetime | None):
        revoked_by (None | SeoSiteConnectionRevokedByType1 | SeoSiteConnectionRevokedByType2Type1 |
            SeoSiteConnectionRevokedByType3Type1):
        target_id (None | UUID): The site's own watch-list row (`getSeoSiteTarget`), once it has one.
        monthly_spend_cap_micros (int | None): The most Zinn® credit this site's tools may spend per calendar month, USD
            micros; `null` is no limit. Set with `updateOrgSeoConnection`.
        org (SeoConnectionOrg):
        created_by_user_id (None | UUID):
    """

    connection_id: UUID
    org_id: UUID
    site_url: str
    site_uuid: str
    status: SeoSiteConnectionStatus
    scopes: list[str]
    method: SeoSiteConnectionMethod
    token_hint: str
    plugin_version: str
    created_at: datetime.datetime
    last_used_at: datetime.datetime | None
    revoked_at: datetime.datetime | None
    revoked_by: (
        None
        | SeoSiteConnectionRevokedByType1
        | SeoSiteConnectionRevokedByType2Type1
        | SeoSiteConnectionRevokedByType3Type1
    )
    target_id: None | UUID
    monthly_spend_cap_micros: int | None
    org: SeoConnectionOrg
    created_by_user_id: None | UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        org_id = str(self.org_id)

        site_url = self.site_url

        site_uuid = self.site_uuid

        status = self.status.value

        scopes = self.scopes

        method = self.method.value

        token_hint = self.token_hint

        plugin_version = self.plugin_version

        created_at = self.created_at.isoformat()

        last_used_at: None | str
        if isinstance(self.last_used_at, datetime.datetime):
            last_used_at = self.last_used_at.isoformat()
        else:
            last_used_at = self.last_used_at

        revoked_at: None | str
        if isinstance(self.revoked_at, datetime.datetime):
            revoked_at = self.revoked_at.isoformat()
        else:
            revoked_at = self.revoked_at

        revoked_by: None | str
        if isinstance(self.revoked_by, SeoSiteConnectionRevokedByType1):
            revoked_by = self.revoked_by.value
        elif isinstance(self.revoked_by, SeoSiteConnectionRevokedByType2Type1):
            revoked_by = self.revoked_by.value
        elif isinstance(self.revoked_by, SeoSiteConnectionRevokedByType3Type1):
            revoked_by = self.revoked_by.value
        else:
            revoked_by = self.revoked_by

        target_id: None | str
        if isinstance(self.target_id, UUID):
            target_id = str(self.target_id)
        else:
            target_id = self.target_id

        monthly_spend_cap_micros: int | None
        monthly_spend_cap_micros = self.monthly_spend_cap_micros

        org = self.org.to_dict()

        created_by_user_id: None | str
        if isinstance(self.created_by_user_id, UUID):
            created_by_user_id = str(self.created_by_user_id)
        else:
            created_by_user_id = self.created_by_user_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "org_id": org_id,
                "site_url": site_url,
                "site_uuid": site_uuid,
                "status": status,
                "scopes": scopes,
                "method": method,
                "token_hint": token_hint,
                "plugin_version": plugin_version,
                "created_at": created_at,
                "last_used_at": last_used_at,
                "revoked_at": revoked_at,
                "revoked_by": revoked_by,
                "target_id": target_id,
                "monthly_spend_cap_micros": monthly_spend_cap_micros,
                "org": org,
                "created_by_user_id": created_by_user_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_connection_org import SeoConnectionOrg  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        org_id = UUID(d.pop("org_id"))

        site_url = d.pop("site_url")

        site_uuid = d.pop("site_uuid")

        status = SeoSiteConnectionStatus(d.pop("status"))

        scopes = cast(list[str], d.pop("scopes"))

        method = SeoSiteConnectionMethod(d.pop("method"))

        token_hint = d.pop("token_hint")

        plugin_version = d.pop("plugin_version")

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
            None
            | SeoSiteConnectionRevokedByType1
            | SeoSiteConnectionRevokedByType2Type1
            | SeoSiteConnectionRevokedByType3Type1
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_by_type_1 = SeoSiteConnectionRevokedByType1(data)

                return revoked_by_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_by_type_2_type_1 = SeoSiteConnectionRevokedByType2Type1(data)

                return revoked_by_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_by_type_3_type_1 = SeoSiteConnectionRevokedByType3Type1(data)

                return revoked_by_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SeoSiteConnectionRevokedByType1
                | SeoSiteConnectionRevokedByType2Type1
                | SeoSiteConnectionRevokedByType3Type1,
                data,
            )

        revoked_by = _parse_revoked_by(d.pop("revoked_by"))

        def _parse_target_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                target_id_type_0 = UUID(data)

                return target_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        target_id = _parse_target_id(d.pop("target_id"))

        def _parse_monthly_spend_cap_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_spend_cap_micros = _parse_monthly_spend_cap_micros(d.pop("monthly_spend_cap_micros"))

        org = SeoConnectionOrg.from_dict(d.pop("org"))

        def _parse_created_by_user_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_by_user_id_type_0 = UUID(data)

                return created_by_user_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        created_by_user_id = _parse_created_by_user_id(d.pop("created_by_user_id"))

        admin_seo_site_connection = cls(
            connection_id=connection_id,
            org_id=org_id,
            site_url=site_url,
            site_uuid=site_uuid,
            status=status,
            scopes=scopes,
            method=method,
            token_hint=token_hint,
            plugin_version=plugin_version,
            created_at=created_at,
            last_used_at=last_used_at,
            revoked_at=revoked_at,
            revoked_by=revoked_by,
            target_id=target_id,
            monthly_spend_cap_micros=monthly_spend_cap_micros,
            org=org,
            created_by_user_id=created_by_user_id,
        )

        admin_seo_site_connection.additional_properties = d
        return admin_seo_site_connection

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
