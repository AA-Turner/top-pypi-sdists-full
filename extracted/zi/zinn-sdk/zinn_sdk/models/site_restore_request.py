from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_restore_request_scope import SiteRestoreRequestScope
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteRestoreRequest")


@_attrs_define
class SiteRestoreRequest:
    """
    Attributes:
        backup_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        scope (SiteRestoreRequestScope | Unset): What to put back. `everything` (the default) restores the files and the
            database together. `files` restores only the site's files and leaves the database as it is now; `database`
            restores only the database and leaves every file as it is now. A partial restore is refused with 422 for a site
            that can only be restored whole (an externally hosted site), and `database` is refused with 422 for a backup
            recorded as having no database. Default: SiteRestoreRequestScope.EVERYTHING.
    """

    backup_id: UUID
    scope: SiteRestoreRequestScope | Unset = SiteRestoreRequestScope.EVERYTHING

    def to_dict(self) -> dict[str, Any]:
        backup_id = str(self.backup_id)

        scope: str | Unset = UNSET
        if not isinstance(self.scope, Unset):
            scope = self.scope.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "backup_id": backup_id,
            }
        )
        if scope is not UNSET:
            field_dict["scope"] = scope

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        backup_id = UUID(d.pop("backup_id"))

        _scope = d.pop("scope", UNSET)
        scope: SiteRestoreRequestScope | Unset
        if isinstance(_scope, Unset):
            scope = UNSET
        else:
            scope = SiteRestoreRequestScope(_scope)

        site_restore_request = cls(
            backup_id=backup_id,
            scope=scope,
        )

        return site_restore_request
