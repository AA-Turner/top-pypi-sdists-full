from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_group_colour import SiteGroupColour

T = TypeVar("T", bound="SiteGroup")


@_attrs_define
class SiteGroup:
    """
    Attributes:
        id (UUID):
        name (str): Unique per organisation, case-insensitively. Two groups called `Casino` and `CASINO` are a support
            ticket rather than a feature — nobody can tell them apart in a filter and half the network ends up in each.
        colour (SiteGroupColour): A chip colour from a closed set, never a free hex value. The dashboard draws these
            through the design system's contrast-checked tone tokens; a customer-supplied colour would render as invisible
            text on one theme and pass every gate, because bespoke CSS is valid CSS.
        notes (str): The operator's own note. Never published, never shown to anyone else.
        site_count (int):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    name: str
    colour: SiteGroupColour
    notes: str
    site_count: int
    created_at: datetime.datetime
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        colour = self.colour.value

        notes = self.notes

        site_count = self.site_count

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "colour": colour,
                "notes": notes,
                "site_count": site_count,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        colour = SiteGroupColour(d.pop("colour"))

        notes = d.pop("notes")

        site_count = d.pop("site_count")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        site_group = cls(
            id=id,
            name=name,
            colour=colour,
            notes=notes,
            site_count=site_count,
            created_at=created_at,
            updated_at=updated_at,
        )

        site_group.additional_properties = d
        return site_group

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
