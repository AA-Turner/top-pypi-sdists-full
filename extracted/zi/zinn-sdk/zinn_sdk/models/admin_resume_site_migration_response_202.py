from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_site_migration import AdminSiteMigration


T = TypeVar("T", bound="AdminResumeSiteMigrationResponse202")


@_attrs_define
class AdminResumeSiteMigrationResponse202:
    """
    Attributes:
        data (AdminSiteMigration): One customer's inbound site migration as support sees it (L37, s1014).
    """

    data: AdminSiteMigration

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_site_migration import AdminSiteMigration  # noqa: PLC0415

        d = dict(src_dict)
        data = AdminSiteMigration.from_dict(d.pop("data"))

        admin_resume_site_migration_response_202 = cls(
            data=data,
        )

        return admin_resume_site_migration_response_202
