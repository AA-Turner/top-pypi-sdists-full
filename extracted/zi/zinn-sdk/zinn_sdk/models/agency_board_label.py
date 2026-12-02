from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_label_colour import AgencyBoardLabelColour

T = TypeVar("T", bound="AgencyBoardLabel")


@_attrs_define
class AgencyBoardLabel:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        colour (AgencyBoardLabelColour): ⛔ A palette **token**, never a hex string. The consoles render in the viewer's
            theme and every colour the design system owns has a dark variant; a hex an agency picked in daylight is a white-
            on-white chip at night, on a screen no type, test or gate can check because the value is data rather than code.
        position (int):
    """

    id: UUID
    board_id: UUID
    name: str
    colour: AgencyBoardLabelColour
    position: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        board_id = str(self.board_id)

        name = self.name

        colour = self.colour.value

        position = self.position

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "board_id": board_id,
                "name": name,
                "colour": colour,
                "position": position,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        board_id = UUID(d.pop("board_id"))

        name = d.pop("name")

        colour = AgencyBoardLabelColour(d.pop("colour"))

        position = d.pop("position")

        agency_board_label = cls(
            id=id,
            board_id=board_id,
            name=name,
            colour=colour,
            position=position,
        )

        agency_board_label.additional_properties = d
        return agency_board_label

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
