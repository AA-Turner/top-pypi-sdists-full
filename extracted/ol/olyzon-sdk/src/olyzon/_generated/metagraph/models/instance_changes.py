from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.instance_changes_properties import InstanceChangesProperties
    from ..models.link_change import LinkChange


T = TypeVar("T", bound="InstanceChanges")


@_attrs_define
class InstanceChanges:
    """Changes to an instance: only what is given changes; `null` clears an
    optional value; for each verb in `links`, its links are replaced by those
    given (a move is a change of the verb that attaches it), other verbs left
    as they are.

        Attributes:
            name (str | Unset): A node's name: at least one non-blank character, stored trimmed.
            properties (InstanceChangesProperties | Unset): The workspace's values to change, by key; `null` clears one.
            links (list[LinkChange] | Unset):
    """

    name: str | Unset = UNSET
    properties: InstanceChangesProperties | Unset = UNSET
    links: list[LinkChange] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.instance_changes_properties import InstanceChangesProperties  # noqa: PLC0415
        from ..models.link_change import LinkChange  # noqa: PLC0415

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
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if properties is not UNSET:
            field_dict["properties"] = properties
        if links is not UNSET:
            field_dict["links"] = links

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.instance_changes_properties import InstanceChangesProperties  # noqa: PLC0415
        from ..models.link_change import LinkChange  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        _properties = d.pop("properties", UNSET)
        properties: InstanceChangesProperties | Unset
        if isinstance(_properties, Unset):
            properties = UNSET
        else:
            properties = InstanceChangesProperties.from_dict(_properties)

        _links = d.pop("links", UNSET)
        links: list[LinkChange] | Unset = UNSET
        if _links is not UNSET:
            links = []
            for links_item_data in _links:
                links_item = LinkChange.from_dict(links_item_data)

                links.append(links_item)

        instance_changes = cls(
            name=name,
            properties=properties,
            links=links,
        )

        instance_changes.additional_properties = d
        return instance_changes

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
