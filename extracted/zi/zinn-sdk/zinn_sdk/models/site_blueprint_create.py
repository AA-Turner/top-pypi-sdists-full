from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteBlueprintCreate")


@_attrs_define
class SiteBlueprintCreate:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        notes (str | Unset):
        backup_id (None | Unset | UUID): An existing **stored** backup of that site to adopt, instead of taking a new
            one. Adopting spends none of the site's three-per-rolling-day on-demand allowance and makes the blueprint
            `ready` immediately — which is what a customer wants when this morning's site is broken and last night's backup
            is the template they mean. A backup that is not on this site, is not stored, or already backs another blueprint
            is refused.
    """

    site_id: UUID
    name: str
    notes: str | Unset = UNSET
    backup_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        name = self.name

        notes = self.notes

        backup_id: None | str | Unset
        if isinstance(self.backup_id, Unset):
            backup_id = UNSET
        elif isinstance(self.backup_id, UUID):
            backup_id = str(self.backup_id)
        else:
            backup_id = self.backup_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "name": name,
            }
        )
        if notes is not UNSET:
            field_dict["notes"] = notes
        if backup_id is not UNSET:
            field_dict["backup_id"] = backup_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        name = d.pop("name")

        notes = d.pop("notes", UNSET)

        def _parse_backup_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                backup_id_type_0 = UUID(data)

                return backup_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        backup_id = _parse_backup_id(d.pop("backup_id", UNSET))

        site_blueprint_create = cls(
            site_id=site_id,
            name=name,
            notes=notes,
            backup_id=backup_id,
        )

        site_blueprint_create.additional_properties = d
        return site_blueprint_create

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
