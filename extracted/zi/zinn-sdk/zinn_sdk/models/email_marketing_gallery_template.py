from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_gallery_template_category import EmailMarketingGalleryTemplateCategory

if TYPE_CHECKING:
    from ..models.email_marketing_campaign_block import EmailMarketingCampaignBlock


T = TypeVar("T", bound="EmailMarketingGalleryTemplate")


@_attrs_define
class EmailMarketingGalleryTemplate:
    """One ready-made template, every word in the requested language.

    Attributes:
        id (str):
        category (EmailMarketingGalleryTemplateCategory):
        name (str):
        description (str):
        subject (str):
        preheader (str):
        blocks (list[EmailMarketingCampaignBlock]):
        html (str): The layout compiled in the organisation's brand kit (the card preview).
    """

    id: str
    category: EmailMarketingGalleryTemplateCategory
    name: str
    description: str
    subject: str
    preheader: str
    blocks: list[EmailMarketingCampaignBlock]
    html: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        category = self.category.value

        name = self.name

        description = self.description

        subject = self.subject

        preheader = self.preheader

        blocks = []
        for blocks_item_data in self.blocks:
            blocks_item = blocks_item_data.to_dict()
            blocks.append(blocks_item)

        html = self.html

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "category": category,
                "name": name,
                "description": description,
                "subject": subject,
                "preheader": preheader,
                "blocks": blocks,
                "html": html,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_campaign_block import EmailMarketingCampaignBlock  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        category = EmailMarketingGalleryTemplateCategory(d.pop("category"))

        name = d.pop("name")

        description = d.pop("description")

        subject = d.pop("subject")

        preheader = d.pop("preheader")

        blocks = []
        _blocks = d.pop("blocks")
        for blocks_item_data in _blocks:
            blocks_item = EmailMarketingCampaignBlock.from_dict(blocks_item_data)

            blocks.append(blocks_item)

        html = d.pop("html")

        email_marketing_gallery_template = cls(
            id=id,
            category=category,
            name=name,
            description=description,
            subject=subject,
            preheader=preheader,
            blocks=blocks,
            html=html,
        )

        email_marketing_gallery_template.additional_properties = d
        return email_marketing_gallery_template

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
