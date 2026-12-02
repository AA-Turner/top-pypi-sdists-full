from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="LinkSetEntry")


@_attrs_define
class LinkSetEntry:
    """
    Attributes:
        url (str): The destination. Must start with `https://` (or `http://`).
        anchor_texts (list[str]): Every wording you want used for this URL. The destination's share is split evenly
            between them, so one page linked with four phrasings gets each phrasing a quarter of the time — which is what
            keeps a network's anchor profile natural.
        id (UUID | Unset):
        weight_percent (float | None | Unset): This destination's share of all placements. **`null` means "you did not
            say"**, not zero: leave every share blank and the links rotate evenly; set some and the rest share what is left.
            Refused when the stated shares add up to more than 100, or reach 100 while other links have none — those links
            would be stored, listed, and never placed.
        position (int | Unset):
    """

    url: str
    anchor_texts: list[str]
    id: UUID | Unset = UNSET
    weight_percent: float | None | Unset = UNSET
    position: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        anchor_texts = self.anchor_texts

        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        weight_percent: float | None | Unset
        if isinstance(self.weight_percent, Unset):
            weight_percent = UNSET
        else:
            weight_percent = self.weight_percent

        position = self.position

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "anchor_texts": anchor_texts,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if weight_percent is not UNSET:
            field_dict["weight_percent"] = weight_percent
        if position is not UNSET:
            field_dict["position"] = position

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        anchor_texts = cast(list[str], d.pop("anchor_texts"))

        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        def _parse_weight_percent(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        weight_percent = _parse_weight_percent(d.pop("weight_percent", UNSET))

        position = d.pop("position", UNSET)

        link_set_entry = cls(
            url=url,
            anchor_texts=anchor_texts,
            id=id,
            weight_percent=weight_percent,
            position=position,
        )

        link_set_entry.additional_properties = d
        return link_set_entry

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
