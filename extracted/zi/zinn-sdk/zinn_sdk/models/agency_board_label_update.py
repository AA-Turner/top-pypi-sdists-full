from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_label_colour import AgencyBoardLabelColour
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyBoardLabelUpdate")


@_attrs_define
class AgencyBoardLabelUpdate:
    """
    Attributes:
        name (str | Unset):
        colour (AgencyBoardLabelColour | Unset): ⛔ A palette **token**, never a hex string. The consoles render in the
            viewer's theme and every colour the design system owns has a dark variant; a hex an agency picked in daylight is
            a white-on-white chip at night, on a screen no type, test or gate can check because the value is data rather
            than code.
    """

    name: str | Unset = UNSET
    colour: AgencyBoardLabelColour | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        colour: str | Unset = UNSET
        if not isinstance(self.colour, Unset):
            colour = self.colour.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if colour is not UNSET:
            field_dict["colour"] = colour

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        _colour = d.pop("colour", UNSET)
        colour: AgencyBoardLabelColour | Unset
        if isinstance(_colour, Unset):
            colour = UNSET
        else:
            colour = AgencyBoardLabelColour(_colour)

        agency_board_label_update = cls(
            name=name,
            colour=colour,
        )

        agency_board_label_update.additional_properties = d
        return agency_board_label_update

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
