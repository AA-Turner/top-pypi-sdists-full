from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteMakerPluginPlanGeneratedType0")


@_attrs_define
class SiteMakerPluginPlanGeneratedType0:
    """The custom plugin, when the site needs one. Its source is deliberately not returned; ask for it at publish time and
    it is regenerated and re-scanned there.

        Attributes:
            slug (str):
            name (str):
            description (str):
            lines (int):
    """

    slug: str
    name: str
    description: str
    lines: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        name = self.name

        description = self.description

        lines = self.lines

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "name": name,
                "description": description,
                "lines": lines,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        name = d.pop("name")

        description = d.pop("description")

        lines = d.pop("lines")

        site_maker_plugin_plan_generated_type_0 = cls(
            slug=slug,
            name=name,
            description=description,
            lines=lines,
        )

        site_maker_plugin_plan_generated_type_0.additional_properties = d
        return site_maker_plugin_plan_generated_type_0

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
