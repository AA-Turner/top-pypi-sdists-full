from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_word_press_abilities_abilities_item_input_schema import (
        SiteWordPressAbilitiesAbilitiesItemInputSchema,
    )


T = TypeVar("T", bound="SiteWordPressAbilitiesAbilitiesItem")


@_attrs_define
class SiteWordPressAbilitiesAbilitiesItem:
    """
    Attributes:
        name (str):  Example: pbs/create-page.
        plugin (str): The plugin's MCP server id. Example: page-builder-sandwich.
        description (str):
        input_schema (SiteWordPressAbilitiesAbilitiesItemInputSchema):
        read_only (bool):
        destructive (bool):
    """

    name: str
    plugin: str
    description: str
    input_schema: SiteWordPressAbilitiesAbilitiesItemInputSchema
    read_only: bool
    destructive: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        plugin = self.plugin

        description = self.description

        input_schema = self.input_schema.to_dict()

        read_only = self.read_only

        destructive = self.destructive

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "plugin": plugin,
                "description": description,
                "input_schema": input_schema,
                "read_only": read_only,
                "destructive": destructive,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_word_press_abilities_abilities_item_input_schema import (
            SiteWordPressAbilitiesAbilitiesItemInputSchema,  # noqa: PLC0415
        )

        d = dict(src_dict)
        name = d.pop("name")

        plugin = d.pop("plugin")

        description = d.pop("description")

        input_schema = SiteWordPressAbilitiesAbilitiesItemInputSchema.from_dict(d.pop("input_schema"))

        read_only = d.pop("read_only")

        destructive = d.pop("destructive")

        site_word_press_abilities_abilities_item = cls(
            name=name,
            plugin=plugin,
            description=description,
            input_schema=input_schema,
            read_only=read_only,
            destructive=destructive,
        )

        site_word_press_abilities_abilities_item.additional_properties = d
        return site_word_press_abilities_abilities_item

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
