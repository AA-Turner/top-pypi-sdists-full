from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.account_import_site_status import AccountImportSiteStatus

if TYPE_CHECKING:
    from ..models.account_import_site_migration_type_0 import AccountImportSiteMigrationType0
    from ..models.account_import_site_refusal_type_0 import AccountImportSiteRefusalType0


T = TypeVar("T", bound="AccountImportSite")


@_attrs_define
class AccountImportSite:
    """
    Attributes:
        domain (str):
        status (AccountImportSiteStatus):
        error_code (str):
        refusal (AccountImportSiteRefusalType0 | None):
        site_id (None | UUID):
        migration (AccountImportSiteMigrationType0 | None):
    """

    domain: str
    status: AccountImportSiteStatus
    error_code: str
    refusal: AccountImportSiteRefusalType0 | None
    site_id: None | UUID
    migration: AccountImportSiteMigrationType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.account_import_site_migration_type_0 import AccountImportSiteMigrationType0  # noqa: PLC0415
        from ..models.account_import_site_refusal_type_0 import AccountImportSiteRefusalType0  # noqa: PLC0415

        domain = self.domain

        status = self.status.value

        error_code = self.error_code

        refusal: dict[str, Any] | None
        if isinstance(self.refusal, AccountImportSiteRefusalType0):
            refusal = self.refusal.to_dict()
        else:
            refusal = self.refusal

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        migration: dict[str, Any] | None
        if isinstance(self.migration, AccountImportSiteMigrationType0):
            migration = self.migration.to_dict()
        else:
            migration = self.migration

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "status": status,
                "error_code": error_code,
                "refusal": refusal,
                "site_id": site_id,
                "migration": migration,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.account_import_site_migration_type_0 import AccountImportSiteMigrationType0  # noqa: PLC0415
        from ..models.account_import_site_refusal_type_0 import AccountImportSiteRefusalType0  # noqa: PLC0415

        d = dict(src_dict)
        domain = d.pop("domain")

        status = AccountImportSiteStatus(d.pop("status"))

        error_code = d.pop("error_code")

        def _parse_refusal(data: object) -> AccountImportSiteRefusalType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                refusal_type_0 = AccountImportSiteRefusalType0.from_dict(data)

                return refusal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AccountImportSiteRefusalType0 | None, data)

        refusal = _parse_refusal(d.pop("refusal"))

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_1 = UUID(data)

                return site_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        def _parse_migration(data: object) -> AccountImportSiteMigrationType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                migration_type_0 = AccountImportSiteMigrationType0.from_dict(data)

                return migration_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AccountImportSiteMigrationType0 | None, data)

        migration = _parse_migration(d.pop("migration"))

        account_import_site = cls(
            domain=domain,
            status=status,
            error_code=error_code,
            refusal=refusal,
            site_id=site_id,
            migration=migration,
        )

        account_import_site.additional_properties = d
        return account_import_site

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
