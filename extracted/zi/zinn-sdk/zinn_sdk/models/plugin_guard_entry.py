from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_guard_entry_match_type import PluginGuardEntryMatchType
from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginGuardEntry")


@_attrs_define
class PluginGuardEntry:
    """
    Attributes:
        id (UUID):
        match_type (PluginGuardEntryMatchType):
        value (str):
        reason (str): Staff only; never shown to customers.
        remove_existing (bool): A confirmed copy on a site is moved out (subject to the policy).
        enabled (bool):
        source (str): `v1` for the imported list, `staff` for one added here.
        added_by (str | Unset):
        created_at (datetime.datetime | Unset):
        updated_at (datetime.datetime | Unset):
        last_hit_at (datetime.datetime | None | Unset):
        hits_total (int | Unset):
        refused_total (int | Unset):
        quarantined_total (int | Unset):
    """

    id: UUID
    match_type: PluginGuardEntryMatchType
    value: str
    reason: str
    remove_existing: bool
    enabled: bool
    source: str
    added_by: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    last_hit_at: datetime.datetime | None | Unset = UNSET
    hits_total: int | Unset = UNSET
    refused_total: int | Unset = UNSET
    quarantined_total: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        match_type = self.match_type.value

        value = self.value

        reason = self.reason

        remove_existing = self.remove_existing

        enabled = self.enabled

        source = self.source

        added_by = self.added_by

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        last_hit_at: None | str | Unset
        if isinstance(self.last_hit_at, Unset):
            last_hit_at = UNSET
        elif isinstance(self.last_hit_at, datetime.datetime):
            last_hit_at = self.last_hit_at.isoformat()
        else:
            last_hit_at = self.last_hit_at

        hits_total = self.hits_total

        refused_total = self.refused_total

        quarantined_total = self.quarantined_total

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "match_type": match_type,
                "value": value,
                "reason": reason,
                "remove_existing": remove_existing,
                "enabled": enabled,
                "source": source,
            }
        )
        if added_by is not UNSET:
            field_dict["added_by"] = added_by
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if last_hit_at is not UNSET:
            field_dict["last_hit_at"] = last_hit_at
        if hits_total is not UNSET:
            field_dict["hits_total"] = hits_total
        if refused_total is not UNSET:
            field_dict["refused_total"] = refused_total
        if quarantined_total is not UNSET:
            field_dict["quarantined_total"] = quarantined_total

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        match_type = PluginGuardEntryMatchType(d.pop("match_type"))

        value = d.pop("value")

        reason = d.pop("reason")

        remove_existing = d.pop("remove_existing")

        enabled = d.pop("enabled")

        source = d.pop("source")

        added_by = d.pop("added_by", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        def _parse_last_hit_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_hit_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_hit_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_hit_at = _parse_last_hit_at(d.pop("last_hit_at", UNSET))

        hits_total = d.pop("hits_total", UNSET)

        refused_total = d.pop("refused_total", UNSET)

        quarantined_total = d.pop("quarantined_total", UNSET)

        plugin_guard_entry = cls(
            id=id,
            match_type=match_type,
            value=value,
            reason=reason,
            remove_existing=remove_existing,
            enabled=enabled,
            source=source,
            added_by=added_by,
            created_at=created_at,
            updated_at=updated_at,
            last_hit_at=last_hit_at,
            hits_total=hits_total,
            refused_total=refused_total,
            quarantined_total=quarantined_total,
        )

        plugin_guard_entry.additional_properties = d
        return plugin_guard_entry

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
