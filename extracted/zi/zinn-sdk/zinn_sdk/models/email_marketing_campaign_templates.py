from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.email_marketing_gallery_template import EmailMarketingGalleryTemplate
    from ..models.email_marketing_saved_campaign_template import EmailMarketingSavedCampaignTemplate


T = TypeVar("T", bound="EmailMarketingCampaignTemplates")


@_attrs_define
class EmailMarketingCampaignTemplates:
    """
    Attributes:
        locale (str):
        gallery (list[EmailMarketingGalleryTemplate]):
        saved (list[EmailMarketingSavedCampaignTemplate]):
    """

    locale: str
    gallery: list[EmailMarketingGalleryTemplate]
    saved: list[EmailMarketingSavedCampaignTemplate]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        gallery = []
        for gallery_item_data in self.gallery:
            gallery_item = gallery_item_data.to_dict()
            gallery.append(gallery_item)

        saved = []
        for saved_item_data in self.saved:
            saved_item = saved_item_data.to_dict()
            saved.append(saved_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "locale": locale,
                "gallery": gallery,
                "saved": saved,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_gallery_template import EmailMarketingGalleryTemplate  # noqa: PLC0415
        from ..models.email_marketing_saved_campaign_template import EmailMarketingSavedCampaignTemplate  # noqa: PLC0415

        d = dict(src_dict)
        locale = d.pop("locale")

        gallery = []
        _gallery = d.pop("gallery")
        for gallery_item_data in _gallery:
            gallery_item = EmailMarketingGalleryTemplate.from_dict(gallery_item_data)

            gallery.append(gallery_item)

        saved = []
        _saved = d.pop("saved")
        for saved_item_data in _saved:
            saved_item = EmailMarketingSavedCampaignTemplate.from_dict(saved_item_data)

            saved.append(saved_item)

        email_marketing_campaign_templates = cls(
            locale=locale,
            gallery=gallery,
            saved=saved,
        )

        email_marketing_campaign_templates.additional_properties = d
        return email_marketing_campaign_templates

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
