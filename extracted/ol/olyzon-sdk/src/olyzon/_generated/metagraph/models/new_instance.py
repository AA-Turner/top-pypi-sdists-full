from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.link import Link
    from ..models.new_instance_properties import NewInstanceProperties


T = TypeVar("T", bound="NewInstance")


@_attrs_define
class NewInstance:
    """An instance to create: its name, Olyzon's values (every required one)
    as fields of their own, the workspace's in `properties`, and its links
    (every required verb), as the entity's `schema` says.

        Attributes:
            name (str): A node's name: at least one non-blank character, stored trimmed.
            properties (NewInstanceProperties | Unset): The workspace's values, by key; an extensible select takes a label
                too.
            links (list[Link] | Unset):
    """

    name: str
    properties: NewInstanceProperties | Unset = UNSET
    links: list[Link] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.link import Link  # noqa: PLC0415
        from ..models.new_instance_properties import NewInstanceProperties  # noqa: PLC0415

        name = self.name

        properties: dict[str, Any] | Unset = UNSET
        if not isinstance(self.properties, Unset):
            properties = self.properties.to_dict()

        links: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.links, Unset):
            links = []
            for links_item_data in self.links:
                links_item = links_item_data.to_dict()
                links.append(links_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
            }
        )
        if properties is not UNSET:
            field_dict["properties"] = properties
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.link import Link  # noqa: PLC0415
        from ..models.new_instance_properties import NewInstanceProperties  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        _properties = d.pop("properties", UNSET)
        properties: NewInstanceProperties | Unset
        if isinstance(_properties, Unset):
            properties = UNSET
        else:
            properties = NewInstanceProperties.from_dict(_properties)

        _links = d.pop("links", UNSET)
        links: list[Link] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = Link.from_dict(links_item_data)

                links.append(links_item)

        new_instance = cls(
            name=name,
            properties=properties,
            links=links,
        )

        new_instance.additional_properties = d
        return new_instance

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
