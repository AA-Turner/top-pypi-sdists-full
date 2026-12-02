from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_view_definition import AgencyBoardViewDefinition


T = TypeVar("T", bound="AgencyBoardView")


@_attrs_define
class AgencyBoardView:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        definition (AgencyBoardViewDefinition): The filters, grouping and search that make up one cut of a board. ⛔
            Unknown keys are DROPPED on save rather than refused, so a newer console's extra control does not 400 against an
            older engine mid-deploy — and dropping is safe because no value here is ever executed.
        is_default (bool): What a member sees on opening this board cold. At most one per board.
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    board_id: UUID
    name: str
    definition: AgencyBoardViewDefinition
    is_default: bool
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        board_id = str(self.board_id)

        name = self.name

        definition = self.definition.to_dict()

        is_default = self.is_default

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "board_id": board_id,
                "name": name,
                "definition": definition,
                "is_default": is_default,
            }
        )
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_view_definition import AgencyBoardViewDefinition  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        board_id = UUID(d.pop("board_id"))

        name = d.pop("name")

        definition = AgencyBoardViewDefinition.from_dict(d.pop("definition"))

        is_default = d.pop("is_default")

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        agency_board_view = cls(
            id=id,
            board_id=board_id,
            name=name,
            definition=definition,
            is_default=is_default,
            created_at=created_at,
        )

        agency_board_view.additional_properties = d
        return agency_board_view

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
