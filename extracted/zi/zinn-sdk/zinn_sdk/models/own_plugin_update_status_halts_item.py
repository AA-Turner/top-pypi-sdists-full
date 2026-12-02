from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="OwnPluginUpdateStatusHaltsItem")


@_attrs_define
class OwnPluginUpdateStatusHaltsItem:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        slug (str):
        version (str):
        reason (str):
        failed_sites (int):
        halted_at (datetime.datetime):
        released_at (datetime.datetime | None):
        released_by (str):
    """

    id: UUID
    slug: str
    version: str
    reason: str
    failed_sites: int
    halted_at: datetime.datetime
    released_at: datetime.datetime | None
    released_by: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        slug = self.slug

        version = self.version

        reason = self.reason

        failed_sites = self.failed_sites

        halted_at = self.halted_at.isoformat()

        released_at: None | str
        if isinstance(self.released_at, datetime.datetime):
            released_at = self.released_at.isoformat()
        else:
            released_at = self.released_at

        released_by = self.released_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "slug": slug,
                "version": version,
                "reason": reason,
                "failed_sites": failed_sites,
                "halted_at": halted_at,
                "released_at": released_at,
                "released_by": released_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        slug = d.pop("slug")

        version = d.pop("version")

        reason = d.pop("reason")

        failed_sites = d.pop("failed_sites")

        halted_at = datetime.datetime.fromisoformat(d.pop("halted_at"))

        def _parse_released_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                released_at_type_0 = datetime.datetime.fromisoformat(data)

                return released_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        released_at = _parse_released_at(d.pop("released_at"))

        released_by = d.pop("released_by")

        own_plugin_update_status_halts_item = cls(
            id=id,
            slug=slug,
            version=version,
            reason=reason,
            failed_sites=failed_sites,
            halted_at=halted_at,
            released_at=released_at,
            released_by=released_by,
        )

        own_plugin_update_status_halts_item.additional_properties = d
        return own_plugin_update_status_halts_item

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
