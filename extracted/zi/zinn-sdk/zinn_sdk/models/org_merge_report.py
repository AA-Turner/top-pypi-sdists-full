from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.org_merge_table import OrgMergeTable


T = TypeVar("T", bound="OrgMergeReport")


@_attrs_define
class OrgMergeReport:
    """The full account of a merge. `rowsMoved + rowsRetained + rowsConflicted` covers every row the source held, and
    `rowsDiscarded` counts the declared duplicates that were removed with their contents captured.

        Attributes:
            source_org_id (UUID):
            target_org_id (UUID):
            dry_run (bool): True when nothing was committed.
            rows_moved (int):
            rows_conflicted (int):
            rows_retained (int):
            rows_discarded (int):
            tables_scanned (int): Every org-scoped model examined, including the empty ones.
            source_archived (bool): Whether the source organization was closed and detached.
            tables (list[OrgMergeTable]): Only the models that held something. The empty ones are omitted.
            children_reparented (list[UUID] | Unset):
            memberships_moved (list[str] | Unset):
            memberships_deduped (list[str] | Unset): Memberships the destination already held, so the duplicate was dropped.
            notes (list[str] | Unset):
    """

    source_org_id: UUID
    target_org_id: UUID
    dry_run: bool
    rows_moved: int
    rows_conflicted: int
    rows_retained: int
    rows_discarded: int
    tables_scanned: int
    source_archived: bool
    tables: list[OrgMergeTable]
    children_reparented: list[UUID] | Unset = UNSET
    memberships_moved: list[str] | Unset = UNSET
    memberships_deduped: list[str] | Unset = UNSET
    notes: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source_org_id = str(self.source_org_id)

        target_org_id = str(self.target_org_id)

        dry_run = self.dry_run

        rows_moved = self.rows_moved

        rows_conflicted = self.rows_conflicted

        rows_retained = self.rows_retained

        rows_discarded = self.rows_discarded

        tables_scanned = self.tables_scanned

        source_archived = self.source_archived

        tables = []
        for tables_item_data in self.tables:
            tables_item = tables_item_data.to_dict()
            tables.append(tables_item)

        children_reparented: list[str] | Unset = UNSET
        if not isinstance(self.children_reparented, Unset):
            children_reparented = []
            for children_reparented_item_data in self.children_reparented:
                children_reparented_item = str(children_reparented_item_data)
                children_reparented.append(children_reparented_item)

        memberships_moved: list[str] | Unset = UNSET
        if not isinstance(self.memberships_moved, Unset):
            memberships_moved = self.memberships_moved

        memberships_deduped: list[str] | Unset = UNSET
        if not isinstance(self.memberships_deduped, Unset):
            memberships_deduped = self.memberships_deduped

        notes: list[str] | Unset = UNSET
        if not isinstance(self.notes, Unset):
            notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source_org_id": source_org_id,
                "target_org_id": target_org_id,
                "dry_run": dry_run,
                "rows_moved": rows_moved,
                "rows_conflicted": rows_conflicted,
                "rows_retained": rows_retained,
                "rows_discarded": rows_discarded,
                "tables_scanned": tables_scanned,
                "source_archived": source_archived,
                "tables": tables,
            }
        )
        if children_reparented is not UNSET:
            field_dict["children_reparented"] = children_reparented
        if memberships_moved is not UNSET:
            field_dict["memberships_moved"] = memberships_moved
        if memberships_deduped is not UNSET:
            field_dict["memberships_deduped"] = memberships_deduped
        if notes is not UNSET:
            field_dict["notes"] = notes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.org_merge_table import OrgMergeTable  # noqa: PLC0415

        d = dict(src_dict)
        source_org_id = UUID(d.pop("source_org_id"))

        target_org_id = UUID(d.pop("target_org_id"))

        dry_run = d.pop("dry_run")

        rows_moved = d.pop("rows_moved")

        rows_conflicted = d.pop("rows_conflicted")

        rows_retained = d.pop("rows_retained")

        rows_discarded = d.pop("rows_discarded")

        tables_scanned = d.pop("tables_scanned")

        source_archived = d.pop("source_archived")

        tables = []
        _tables = d.pop("tables")
        for tables_item_data in _tables:
            tables_item = OrgMergeTable.from_dict(tables_item_data)

            tables.append(tables_item)

        _children_reparented = d.pop("children_reparented", UNSET)
        children_reparented: list[UUID] | Unset = UNSET
        if _children_reparented is not UNSET:
            children_reparented = []
            for children_reparented_item_data in _children_reparented:
                children_reparented_item = UUID(children_reparented_item_data)

                children_reparented.append(children_reparented_item)

        memberships_moved = cast(list[str], d.pop("memberships_moved", UNSET))

        memberships_deduped = cast(list[str], d.pop("memberships_deduped", UNSET))

        notes = cast(list[str], d.pop("notes", UNSET))

        org_merge_report = cls(
            source_org_id=source_org_id,
            target_org_id=target_org_id,
            dry_run=dry_run,
            rows_moved=rows_moved,
            rows_conflicted=rows_conflicted,
            rows_retained=rows_retained,
            rows_discarded=rows_discarded,
            tables_scanned=tables_scanned,
            source_archived=source_archived,
            tables=tables,
            children_reparented=children_reparented,
            memberships_moved=memberships_moved,
            memberships_deduped=memberships_deduped,
            notes=notes,
        )

        org_merge_report.additional_properties = d
        return org_merge_report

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
