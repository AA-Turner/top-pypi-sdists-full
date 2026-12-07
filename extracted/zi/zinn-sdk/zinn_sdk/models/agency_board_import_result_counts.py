from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AgencyBoardImportResultCounts")


@_attrs_define
class AgencyBoardImportResultCounts:
    """
    Attributes:
        columns (int):
        cards (int):
        archived_cards (int):
        labels (int):
        checklist_items (int):
        comments (int):
        skipped_closed_lists (int):
        skipped_attachments (int):
    """

    columns: int
    cards: int
    archived_cards: int
    labels: int
    checklist_items: int
    comments: int
    skipped_closed_lists: int
    skipped_attachments: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        columns = self.columns

        cards = self.cards

        archived_cards = self.archived_cards

        labels = self.labels

        checklist_items = self.checklist_items

        comments = self.comments

        skipped_closed_lists = self.skipped_closed_lists

        skipped_attachments = self.skipped_attachments

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "columns": columns,
                "cards": cards,
                "archived_cards": archived_cards,
                "labels": labels,
                "checklist_items": checklist_items,
                "comments": comments,
                "skipped_closed_lists": skipped_closed_lists,
                "skipped_attachments": skipped_attachments,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        columns = d.pop("columns")

        cards = d.pop("cards")

        archived_cards = d.pop("archived_cards")

        labels = d.pop("labels")

        checklist_items = d.pop("checklist_items")

        comments = d.pop("comments")

        skipped_closed_lists = d.pop("skipped_closed_lists")

        skipped_attachments = d.pop("skipped_attachments")

        agency_board_import_result_counts = cls(
            columns=columns,
            cards=cards,
            archived_cards=archived_cards,
            labels=labels,
            checklist_items=checklist_items,
            comments=comments,
            skipped_closed_lists=skipped_closed_lists,
            skipped_attachments=skipped_attachments,
        )

        agency_board_import_result_counts.additional_properties = d
        return agency_board_import_result_counts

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
