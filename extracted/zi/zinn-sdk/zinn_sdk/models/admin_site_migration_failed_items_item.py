from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminSiteMigrationFailedItemsItem")


@_attrs_define
class AdminSiteMigrationFailedItemsItem:
    """
    Attributes:
        kind (str):
        key (str):
        reason (str):
    """

    kind: str
    key: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind

        key = self.key

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "kind": kind,
                "key": key,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = d.pop("kind")

        key = d.pop("key")

        reason = d.pop("reason")

        admin_site_migration_failed_items_item = cls(
            kind=kind,
            key=key,
            reason=reason,
        )

        return admin_site_migration_failed_items_item
