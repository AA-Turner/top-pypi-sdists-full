from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.list_site_mode_templates_response_200_niches_item import ListSiteModeTemplatesResponse200NichesItem
    from ..models.list_site_mode_templates_response_200_templates_item import (
        ListSiteModeTemplatesResponse200TemplatesItem,
    )


T = TypeVar("T", bound="ListSiteModeTemplatesResponse200")


@_attrs_define
class ListSiteModeTemplatesResponse200:
    """
    Attributes:
        templates (list[ListSiteModeTemplatesResponse200TemplatesItem]):
        niches (list[ListSiteModeTemplatesResponse200NichesItem]):
    """

    templates: list[ListSiteModeTemplatesResponse200TemplatesItem]
    niches: list[ListSiteModeTemplatesResponse200NichesItem]

    def to_dict(self) -> dict[str, Any]:
        templates = []
        for templates_item_data in self.templates:
            templates_item = templates_item_data.to_dict()
            templates.append(templates_item)

        niches = []
        for niches_item_data in self.niches:
            niches_item = niches_item_data.to_dict()
            niches.append(niches_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "templates": templates,
                "niches": niches,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_site_mode_templates_response_200_niches_item import (
            ListSiteModeTemplatesResponse200NichesItem,  # noqa: PLC0415
        )
        from ..models.list_site_mode_templates_response_200_templates_item import (
            ListSiteModeTemplatesResponse200TemplatesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        templates = []
        _templates = d.pop("templates")
        for templates_item_data in _templates:
            templates_item = ListSiteModeTemplatesResponse200TemplatesItem.from_dict(templates_item_data)

            templates.append(templates_item)

        niches = []
        _niches = d.pop("niches")
        for niches_item_data in _niches:
            niches_item = ListSiteModeTemplatesResponse200NichesItem.from_dict(niches_item_data)

            niches.append(niches_item)

        list_site_mode_templates_response_200 = cls(
            templates=templates,
            niches=niches,
        )

        return list_site_mode_templates_response_200
