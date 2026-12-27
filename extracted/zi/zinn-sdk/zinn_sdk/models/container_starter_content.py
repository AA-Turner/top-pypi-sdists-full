from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_starter_content_kind import ContainerStarterContentKind

if TYPE_CHECKING:
    from ..models.container_starter_item import ContainerStarterItem


T = TypeVar("T", bound="ContainerStarterContent")


@_attrs_define
class ContainerStarterContent:
    """
    Attributes:
        kind (ContainerStarterContentKind):
        lang (str):
        name (str): Empty when nothing filled it in.
        tagline (str):
        about (str):
        colour (str):
        items (list[ContainerStarterItem]):
        contact (str):
        times (list[str]): The times a visitor can book (`booking` only).
    """

    kind: ContainerStarterContentKind
    lang: str
    name: str
    tagline: str
    about: str
    colour: str
    items: list[ContainerStarterItem]
    contact: str
    times: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        lang = self.lang

        name = self.name

        tagline = self.tagline

        about = self.about

        colour = self.colour

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        contact = self.contact

        times = self.times

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "lang": lang,
                "name": name,
                "tagline": tagline,
                "about": about,
                "colour": colour,
                "items": items,
                "contact": contact,
                "times": times,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_starter_item import ContainerStarterItem  # noqa: PLC0415

        d = dict(src_dict)
        kind = ContainerStarterContentKind(d.pop("kind"))

        lang = d.pop("lang")

        name = d.pop("name")

        tagline = d.pop("tagline")

        about = d.pop("about")

        colour = d.pop("colour")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = ContainerStarterItem.from_dict(items_item_data)

            items.append(items_item)

        contact = d.pop("contact")

        times = cast(list[str], d.pop("times"))

        container_starter_content = cls(
            kind=kind,
            lang=lang,
            name=name,
            tagline=tagline,
            about=about,
            colour=colour,
            items=items,
            contact=contact,
            times=times,
        )

        container_starter_content.additional_properties = d
        return container_starter_content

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
