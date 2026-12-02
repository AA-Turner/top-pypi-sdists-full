from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.campaign_template import CampaignTemplate


T = TypeVar("T", bound="ListCampaignTemplatesResponse200")


@_attrs_define
class ListCampaignTemplatesResponse200:
    """
    Attributes:
        templates (list[CampaignTemplate]):
    """

    templates: list[CampaignTemplate]

    def to_dict(self) -> dict[str, Any]:
        templates = []
        for templates_item_data in self.templates:
            templates_item = templates_item_data.to_dict()
            templates.append(templates_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "templates": templates,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_template import CampaignTemplate  # noqa: PLC0415

        d = dict(src_dict)
        templates = []
        _templates = d.pop("templates")
        for templates_item_data in _templates:
            templates_item = CampaignTemplate.from_dict(templates_item_data)

            templates.append(templates_item)

        list_campaign_templates_response_200 = cls(
            templates=templates,
        )

        return list_campaign_templates_response_200
