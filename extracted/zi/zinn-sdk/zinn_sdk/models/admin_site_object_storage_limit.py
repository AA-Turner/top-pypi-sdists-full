from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminSiteObjectStorageLimit")


@_attrs_define
class AdminSiteObjectStorageLimit:
    """
    Attributes:
        site_id (UUID):
        plan_limit_bytes (int | None):
        override_bytes (int | None):
        limit_bytes (int | None):
        used_bytes (int | None):
        measured_at (datetime.datetime | None):
        uploads_blocked (bool):
    """

    site_id: UUID
    plan_limit_bytes: int | None
    override_bytes: int | None
    limit_bytes: int | None
    used_bytes: int | None
    measured_at: datetime.datetime | None
    uploads_blocked: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        plan_limit_bytes: int | None
        plan_limit_bytes = self.plan_limit_bytes

        override_bytes: int | None
        override_bytes = self.override_bytes

        limit_bytes: int | None
        limit_bytes = self.limit_bytes

        used_bytes: int | None
        used_bytes = self.used_bytes

        measured_at: None | str
        if isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        uploads_blocked = self.uploads_blocked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "plan_limit_bytes": plan_limit_bytes,
                "override_bytes": override_bytes,
                "limit_bytes": limit_bytes,
                "used_bytes": used_bytes,
                "measured_at": measured_at,
                "uploads_blocked": uploads_blocked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        def _parse_plan_limit_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        plan_limit_bytes = _parse_plan_limit_bytes(d.pop("plan_limit_bytes"))

        def _parse_override_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        override_bytes = _parse_override_bytes(d.pop("override_bytes"))

        def _parse_limit_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        limit_bytes = _parse_limit_bytes(d.pop("limit_bytes"))

        def _parse_used_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        used_bytes = _parse_used_bytes(d.pop("used_bytes"))

        def _parse_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        measured_at = _parse_measured_at(d.pop("measured_at"))

        uploads_blocked = d.pop("uploads_blocked")

        admin_site_object_storage_limit = cls(
            site_id=site_id,
            plan_limit_bytes=plan_limit_bytes,
            override_bytes=override_bytes,
            limit_bytes=limit_bytes,
            used_bytes=used_bytes,
            measured_at=measured_at,
            uploads_blocked=uploads_blocked,
        )

        admin_site_object_storage_limit.additional_properties = d
        return admin_site_object_storage_limit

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
