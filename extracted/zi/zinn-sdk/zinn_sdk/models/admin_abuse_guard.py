from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_abuse_guard_counts import AdminAbuseGuardCounts


T = TypeVar("T", bound="AdminAbuseGuard")


@_attrs_define
class AdminAbuseGuard:
    """
    Attributes:
        enabled (bool):
        lock_existing (bool):
        counts (AdminAbuseGuardCounts):
        updated_by (str | Unset):
        updated_at (datetime.datetime | None | Unset):
    """

    enabled: bool
    lock_existing: bool
    counts: AdminAbuseGuardCounts
    updated_by: str | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        lock_existing = self.lock_existing

        counts = self.counts.to_dict()

        updated_by = self.updated_by

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "lock_existing": lock_existing,
                "counts": counts,
            }
        )
        if updated_by is not UNSET:
            field_dict["updated_by"] = updated_by
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_abuse_guard_counts import AdminAbuseGuardCounts  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        lock_existing = d.pop("lock_existing")

        counts = AdminAbuseGuardCounts.from_dict(d.pop("counts"))

        updated_by = d.pop("updated_by", UNSET)

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        admin_abuse_guard = cls(
            enabled=enabled,
            lock_existing=lock_existing,
            counts=counts,
            updated_by=updated_by,
            updated_at=updated_at,
        )

        admin_abuse_guard.additional_properties = d
        return admin_abuse_guard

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
