from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteMakerPluginPlanEnvelopeCatalogueItem")


@_attrs_define
class SiteMakerPluginPlanEnvelopeCatalogueItem:
    """
    Attributes:
        slug (str):
        name (str):
        why (str):
        source (str):
    """

    slug: str
    name: str
    why: str
    source: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        name = self.name

        why = self.why

        source = self.source

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "name": name,
                "why": why,
                "source": source,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        name = d.pop("name")

        why = d.pop("why")

        source = d.pop("source")

        site_maker_plugin_plan_envelope_catalogue_item = cls(
            slug=slug,
            name=name,
            why=why,
            source=source,
        )

        site_maker_plugin_plan_envelope_catalogue_item.additional_properties = d
        return site_maker_plugin_plan_envelope_catalogue_item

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
