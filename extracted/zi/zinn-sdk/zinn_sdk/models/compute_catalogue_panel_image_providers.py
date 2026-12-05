from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeCataloguePanelImageProviders")


@_attrs_define
class ComputeCataloguePanelImageProviders:
    """TESTSERVER r1 (2026-12-04). An image in `images` that the panel is proven on in only some data centres maps to the
    provider ids (as in `data[].id`) that may take it with the panel; an image absent here has no such limit. The picker
    hides the image with the panel on any other data centre, and the order refuses that pair `422`
    (`refusal.compute.panelImageNotSupported`) before anything is charged.

    """

    additional_properties: dict[str, list[str]] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        compute_catalogue_panel_image_providers = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = cast(list[str], prop_dict)

            additional_properties[prop_name] = additional_property

        compute_catalogue_panel_image_providers.additional_properties = additional_properties
        return compute_catalogue_panel_image_providers

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> list[str]:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: list[str]) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
