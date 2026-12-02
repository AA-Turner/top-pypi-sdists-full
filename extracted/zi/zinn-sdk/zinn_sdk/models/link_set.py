from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.link_set_distribution_item import LinkSetDistributionItem
    from ..models.link_set_entry import LinkSetEntry


T = TypeVar("T", bound="LinkSet")


@_attrs_define
class LinkSet:
    """
    Attributes:
        id (UUID):
        name (str):
        notes (str):
        is_archived (bool): An archived set is hidden from the picker and takes no new recipes; the recipes already
            using it keep working. Archiving is offered where deleting is refused.
        entries (list[LinkSetEntry]):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        recipe_count (int): How many recipes point at this set — so a delete button can say so first.
        distribution (list[LinkSetDistributionItem]): The resolved share of every (URL, wording) pair, summing to 100 —
            what will actually happen. Computed by the same function a run uses.
        distribution_error (str): Why there is no distribution, or empty. Separate from `distribution` because an empty
            list also means "this set has no links", and one value for two facts is not an answer.
    """

    id: UUID
    name: str
    notes: str
    is_archived: bool
    entries: list[LinkSetEntry]
    created_at: datetime.datetime
    updated_at: datetime.datetime
    recipe_count: int
    distribution: list[LinkSetDistributionItem]
    distribution_error: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        notes = self.notes

        is_archived = self.is_archived

        entries = []
        for entries_item_data in self.entries:
            entries_item = entries_item_data.to_dict()
            entries.append(entries_item)

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        recipe_count = self.recipe_count

        distribution = []
        for distribution_item_data in self.distribution:
            distribution_item = distribution_item_data.to_dict()
            distribution.append(distribution_item)

        distribution_error = self.distribution_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "notes": notes,
                "is_archived": is_archived,
                "entries": entries,
                "created_at": created_at,
                "updated_at": updated_at,
                "recipe_count": recipe_count,
                "distribution": distribution,
                "distribution_error": distribution_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link_set_distribution_item import LinkSetDistributionItem  # noqa: PLC0415
        from ..models.link_set_entry import LinkSetEntry  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        notes = d.pop("notes")

        is_archived = d.pop("is_archived")

        entries = []
        _entries = d.pop("entries")
        for entries_item_data in _entries:
            entries_item = LinkSetEntry.from_dict(entries_item_data)

            entries.append(entries_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        recipe_count = d.pop("recipe_count")

        distribution = []
        _distribution = d.pop("distribution")
        for distribution_item_data in _distribution:
            distribution_item = LinkSetDistributionItem.from_dict(distribution_item_data)

            distribution.append(distribution_item)

        distribution_error = d.pop("distribution_error")

        link_set = cls(
            id=id,
            name=name,
            notes=notes,
            is_archived=is_archived,
            entries=entries,
            created_at=created_at,
            updated_at=updated_at,
            recipe_count=recipe_count,
            distribution=distribution,
            distribution_error=distribution_error,
        )

        link_set.additional_properties = d
        return link_set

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
