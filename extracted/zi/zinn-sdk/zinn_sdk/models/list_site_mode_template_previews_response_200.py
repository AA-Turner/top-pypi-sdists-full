from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.list_site_mode_template_previews_response_200_mode import ListSiteModeTemplatePreviewsResponse200Mode

if TYPE_CHECKING:
    from ..models.list_site_mode_template_previews_response_200_niches_item import (
        ListSiteModeTemplatePreviewsResponse200NichesItem,
    )
    from ..models.list_site_mode_template_previews_response_200_templates_item import (
        ListSiteModeTemplatePreviewsResponse200TemplatesItem,
    )


T = TypeVar("T", bound="ListSiteModeTemplatePreviewsResponse200")


@_attrs_define
class ListSiteModeTemplatePreviewsResponse200:
    """
    Attributes:
        locale (str):
        mode (ListSiteModeTemplatePreviewsResponse200Mode):
        templates (list[ListSiteModeTemplatePreviewsResponse200TemplatesItem]):
        niches (list[ListSiteModeTemplatePreviewsResponse200NichesItem]):
    """

    locale: str
    mode: ListSiteModeTemplatePreviewsResponse200Mode
    templates: list[ListSiteModeTemplatePreviewsResponse200TemplatesItem]
    niches: list[ListSiteModeTemplatePreviewsResponse200NichesItem]

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        mode = self.mode.value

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
                "locale": locale,
                "mode": mode,
                "templates": templates,
                "niches": niches,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_site_mode_template_previews_response_200_niches_item import (
            ListSiteModeTemplatePreviewsResponse200NichesItem,  # noqa: PLC0415
        )
        from ..models.list_site_mode_template_previews_response_200_templates_item import (
            ListSiteModeTemplatePreviewsResponse200TemplatesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        locale = d.pop("locale")

        mode = ListSiteModeTemplatePreviewsResponse200Mode(d.pop("mode"))

        templates = []
        _templates = d.pop("templates")
        for templates_item_data in _templates:
            templates_item = ListSiteModeTemplatePreviewsResponse200TemplatesItem.from_dict(templates_item_data)

            templates.append(templates_item)

        niches = []
        _niches = d.pop("niches")
        for niches_item_data in _niches:
            niches_item = ListSiteModeTemplatePreviewsResponse200NichesItem.from_dict(niches_item_data)

            niches.append(niches_item)

        list_site_mode_template_previews_response_200 = cls(
            locale=locale,
            mode=mode,
            templates=templates,
            niches=niches,
        )

        return list_site_mode_template_previews_response_200
