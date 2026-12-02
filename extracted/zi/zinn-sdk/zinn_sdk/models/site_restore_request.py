from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteRestoreRequest")


@_attrs_define
class SiteRestoreRequest:
    """
    Attributes:
        backup_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    backup_id: UUID

    def to_dict(self) -> dict[str, Any]:
        backup_id = str(self.backup_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "backup_id": backup_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        backup_id = UUID(d.pop("backup_id"))

        site_restore_request = cls(
            backup_id=backup_id,
        )

        return site_restore_request
