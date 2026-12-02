from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MigrationSourceInventoryUnavailable")


@_attrs_define
class MigrationSourceInventoryUnavailable:
    """⭐ **The most important field here**: `capability -> machine code`, naming what we could not look at. An empty object
    means "we looked and there is nothing else", which is a different claim from "we could not look" — and a client that
    renders the two the same tells a customer they have no mail when in fact we simply could not read it. An `ftp`
    source reads its database through a one-time PHP helper (docs/1296); when it cannot, `site_migration:databases`
    carries one of `bridge_php_not_run`, `bridge_blocked`, `bridge_site_password`, `bridge_site_unreachable`,
    `bridge_site_not_on_source`, `bridge_upload_refused`, `bridge_no_site_domain`, `bridge_no_mysql_in_php`,
    `bridge_config_not_found`, `bridge_database_login_refused` (both fixable with the `database_*` login),
    `bridge_database_not_mysql`, `bridge_query_failed`, or `ftp_login_cannot_reach_mysql` (no site address or no
    database config to look for).

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        migration_source_inventory_unavailable = cls()

        migration_source_inventory_unavailable.additional_properties = d
        return migration_source_inventory_unavailable

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> str:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
