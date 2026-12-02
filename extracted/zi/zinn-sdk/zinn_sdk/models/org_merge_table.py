from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.org_merge_table_discarded_item import OrgMergeTableDiscardedItem


T = TypeVar("T", bound="OrgMergeTable")


@_attrs_define
class OrgMergeTable:
    """What happened to one model's rows.

    Attributes:
        model (str): The Django model label, e.g. `hosting.Site`.
        source_before (int):
        target_before (int):
        moved (int): Rows that left the source organization.
        source_after (int):
        target_after (int):
        conflicts (list[str] | Unset): Primary keys the destination refused, left untouched in the source. A fault to
            settle, never a policy.
        discarded (list[OrgMergeTableDiscardedItem] | Unset): Duplicate singleton rows removed, each captured in full
            (`pk`, `because`, `row`) so the audit holds everything that was deleted.
        retained (bool | Unset): The model is deliberately never moved — a financial or evidentiary record that names
            the organization it was recorded against.
        retained_because (str | Unset): Why this model is retained. Empty unless `retained` is true.
    """

    model: str
    source_before: int
    target_before: int
    moved: int
    source_after: int
    target_after: int
    conflicts: list[str] | Unset = UNSET
    discarded: list[OrgMergeTableDiscardedItem] | Unset = UNSET
    retained: bool | Unset = UNSET
    retained_because: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        model = self.model

        source_before = self.source_before

        target_before = self.target_before

        moved = self.moved

        source_after = self.source_after

        target_after = self.target_after

        conflicts: list[str] | Unset = UNSET
        if not isinstance(self.conflicts, Unset):
            conflicts = self.conflicts

        discarded: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.discarded, Unset):
            discarded = []
            for discarded_item_data in self.discarded:
                discarded_item = discarded_item_data.to_dict()
                discarded.append(discarded_item)

        retained = self.retained

        retained_because = self.retained_because

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "model": model,
                "source_before": source_before,
                "target_before": target_before,
                "moved": moved,
                "source_after": source_after,
                "target_after": target_after,
            }
        )
        if conflicts is not UNSET:
            field_dict["conflicts"] = conflicts
        if discarded is not UNSET:
            field_dict["discarded"] = discarded
        if retained is not UNSET:
            field_dict["retained"] = retained
        if retained_because is not UNSET:
            field_dict["retained_because"] = retained_because

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.org_merge_table_discarded_item import OrgMergeTableDiscardedItem  # noqa: PLC0415

        d = dict(src_dict)
        model = d.pop("model")

        source_before = d.pop("source_before")

        target_before = d.pop("target_before")

        moved = d.pop("moved")

        source_after = d.pop("source_after")

        target_after = d.pop("target_after")

        conflicts = cast(list[str], d.pop("conflicts", UNSET))

        _discarded = d.pop("discarded", UNSET)
        discarded: list[OrgMergeTableDiscardedItem] | Unset = UNSET
        if _discarded is not UNSET:
            discarded = []
            for discarded_item_data in _discarded:
                discarded_item = OrgMergeTableDiscardedItem.from_dict(discarded_item_data)

                discarded.append(discarded_item)

        retained = d.pop("retained", UNSET)

        retained_because = d.pop("retained_because", UNSET)

        org_merge_table = cls(
            model=model,
            source_before=source_before,
            target_before=target_before,
            moved=moved,
            source_after=source_after,
            target_after=target_after,
            conflicts=conflicts,
            discarded=discarded,
            retained=retained,
            retained_because=retained_because,
        )

        org_merge_table.additional_properties = d
        return org_merge_table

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
