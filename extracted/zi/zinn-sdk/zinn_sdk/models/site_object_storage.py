from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteObjectStorage")


@_attrs_define
class SiteObjectStorage:
    """
    Attributes:
        used_bytes (int | None): Bytes stored. Null until the first daily measurement (never a guessed 0).
        object_count (int | None):
        limit_bytes (int | None): The allowance in bytes, or null when the plan states none.
        percent (int | None):
        measured_at (datetime.datetime | None):
        uploads_blocked (bool): True at 100% - new files stay on the site's own disk until there is room.
    """

    used_bytes: int | None
    object_count: int | None
    limit_bytes: int | None
    percent: int | None
    measured_at: datetime.datetime | None
    uploads_blocked: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        used_bytes: int | None
        used_bytes = self.used_bytes

        object_count: int | None
        object_count = self.object_count

        limit_bytes: int | None
        limit_bytes = self.limit_bytes

        percent: int | None
        percent = self.percent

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
                "used_bytes": used_bytes,
                "object_count": object_count,
                "limit_bytes": limit_bytes,
                "percent": percent,
                "measured_at": measured_at,
                "uploads_blocked": uploads_blocked,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_used_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        used_bytes = _parse_used_bytes(d.pop("used_bytes"))

        def _parse_object_count(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        object_count = _parse_object_count(d.pop("object_count"))

        def _parse_limit_bytes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        limit_bytes = _parse_limit_bytes(d.pop("limit_bytes"))

        def _parse_percent(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        percent = _parse_percent(d.pop("percent"))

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

        site_object_storage = cls(
            used_bytes=used_bytes,
            object_count=object_count,
            limit_bytes=limit_bytes,
            percent=percent,
            measured_at=measured_at,
            uploads_blocked=uploads_blocked,
        )

        site_object_storage.additional_properties = d
        return site_object_storage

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
