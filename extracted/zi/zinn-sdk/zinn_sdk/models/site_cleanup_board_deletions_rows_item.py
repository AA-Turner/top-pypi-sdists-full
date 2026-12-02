from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_cleanup_board_deletions_rows_item_reason import SiteCleanupBoardDeletionsRowsItemReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCleanupBoardDeletionsRowsItem")


@_attrs_define
class SiteCleanupBoardDeletionsRowsItem:
    """
    Attributes:
        site_id (UUID):
        org_id (UUID):
        domain (str):
        reason (SiteCleanupBoardDeletionsRowsItemReason):
        deleted_at (datetime.datetime):
        purged_at (datetime.datetime | None | Unset):
        restored_at (datetime.datetime | None | Unset):
    """

    site_id: UUID
    org_id: UUID
    domain: str
    reason: SiteCleanupBoardDeletionsRowsItemReason
    deleted_at: datetime.datetime
    purged_at: datetime.datetime | None | Unset = UNSET
    restored_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        org_id = str(self.org_id)

        domain = self.domain

        reason = self.reason.value

        deleted_at = self.deleted_at.isoformat()

        purged_at: None | str | Unset
        if isinstance(self.purged_at, Unset):
            purged_at = UNSET
        elif isinstance(self.purged_at, datetime.datetime):
            purged_at = self.purged_at.isoformat()
        else:
            purged_at = self.purged_at

        restored_at: None | str | Unset
        if isinstance(self.restored_at, Unset):
            restored_at = UNSET
        elif isinstance(self.restored_at, datetime.datetime):
            restored_at = self.restored_at.isoformat()
        else:
            restored_at = self.restored_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "org_id": org_id,
                "domain": domain,
                "reason": reason,
                "deleted_at": deleted_at,
            }
        )
        if purged_at is not UNSET:
            field_dict["purged_at"] = purged_at
        if restored_at is not UNSET:
            field_dict["restored_at"] = restored_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        org_id = UUID(d.pop("org_id"))

        domain = d.pop("domain")

        reason = SiteCleanupBoardDeletionsRowsItemReason(d.pop("reason"))

        deleted_at = datetime.datetime.fromisoformat(d.pop("deleted_at"))

        def _parse_purged_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                purged_at_type_0 = datetime.datetime.fromisoformat(data)

                return purged_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        purged_at = _parse_purged_at(d.pop("purged_at", UNSET))

        def _parse_restored_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                restored_at_type_0 = datetime.datetime.fromisoformat(data)

                return restored_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        restored_at = _parse_restored_at(d.pop("restored_at", UNSET))

        site_cleanup_board_deletions_rows_item = cls(
            site_id=site_id,
            org_id=org_id,
            domain=domain,
            reason=reason,
            deleted_at=deleted_at,
            purged_at=purged_at,
            restored_at=restored_at,
        )

        site_cleanup_board_deletions_rows_item.additional_properties = d
        return site_cleanup_board_deletions_rows_item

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
