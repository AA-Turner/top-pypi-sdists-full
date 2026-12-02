from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.word_press_site_label_colour import WordPressSiteLabelColour

T = TypeVar("T", bound="WordPressSiteLabel")


@_attrs_define
class WordPressSiteLabel:
    """One of a site's groups, as a label. Show the name always; the colour is a second cue, never the only one.

    Attributes:
        id (UUID):
        name (str):
        colour (WordPressSiteLabelColour):
    """

    id: UUID
    name: str
    colour: WordPressSiteLabelColour

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        colour = self.colour.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "name": name,
                "colour": colour,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        colour = WordPressSiteLabelColour(d.pop("colour"))

        word_press_site_label = cls(
            id=id,
            name=name,
            colour=colour,
        )

        return word_press_site_label
