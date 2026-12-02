from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="BulkInstalledPluginsUnreadableItem")


@_attrs_define
class BulkInstalledPluginsUnreadableItem:
    """
    Attributes:
        site_id (UUID):
        primary_domain (str):
    """

    site_id: UUID
    primary_domain: str

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        primary_domain = self.primary_domain

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "primary_domain": primary_domain,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        primary_domain = d.pop("primary_domain")

        bulk_installed_plugins_unreadable_item = cls(
            site_id=site_id,
            primary_domain=primary_domain,
        )

        return bulk_installed_plugins_unreadable_item
