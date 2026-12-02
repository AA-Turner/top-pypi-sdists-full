from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_rollout_item_status import PluginRolloutItemStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginRolloutItem")


@_attrs_define
class PluginRolloutItem:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (PluginRolloutItemStatus):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_domain (str | Unset):
        note (str | Unset): Operator-facing detail for a failure — the driver's own note.
        settled_at (datetime.datetime | None | Unset):
    """

    site_id: UUID
    status: PluginRolloutItemStatus
    org_id: UUID | Unset = UNSET
    site_domain: str | Unset = UNSET
    note: str | Unset = UNSET
    settled_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        status = self.status.value

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        site_domain = self.site_domain

        note = self.note

        settled_at: None | str | Unset
        if isinstance(self.settled_at, Unset):
            settled_at = UNSET
        elif isinstance(self.settled_at, datetime.datetime):
            settled_at = self.settled_at.isoformat()
        else:
            settled_at = self.settled_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "status": status,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if site_domain is not UNSET:
            field_dict["site_domain"] = site_domain
        if note is not UNSET:
            field_dict["note"] = note
        if settled_at is not UNSET:
            field_dict["settled_at"] = settled_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        status = PluginRolloutItemStatus(d.pop("status"))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        site_domain = d.pop("site_domain", UNSET)

        note = d.pop("note", UNSET)

        def _parse_settled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                settled_at_type_0 = datetime.datetime.fromisoformat(data)

                return settled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        settled_at = _parse_settled_at(d.pop("settled_at", UNSET))

        plugin_rollout_item = cls(
            site_id=site_id,
            status=status,
            org_id=org_id,
            site_domain=site_domain,
            note=note,
            settled_at=settled_at,
        )

        plugin_rollout_item.additional_properties = d
        return plugin_rollout_item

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
