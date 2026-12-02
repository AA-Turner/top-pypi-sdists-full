from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.email_marketing_campaign_translations_locales_item import (
        EmailMarketingCampaignTranslationsLocalesItem,
    )


T = TypeVar("T", bound="EmailMarketingCampaignTranslateResult")


@_attrs_define
class EmailMarketingCampaignTranslateResult:
    """
    Attributes:
        campaign_id (UUID):
        source_locale (str): The language the campaign is written in.
        locales (list[EmailMarketingCampaignTranslationsLocalesItem]):
        started (bool):
    """

    campaign_id: UUID
    source_locale: str
    locales: list[EmailMarketingCampaignTranslationsLocalesItem]
    started: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign_id = str(self.campaign_id)

        source_locale = self.source_locale

        locales = []
        for locales_item_data in self.locales:
            locales_item = locales_item_data.to_dict()
            locales.append(locales_item)

        started = self.started

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "source_locale": source_locale,
                "locales": locales,
                "started": started,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_campaign_translations_locales_item import (
            EmailMarketingCampaignTranslationsLocalesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        campaign_id = UUID(d.pop("campaign_id"))

        source_locale = d.pop("source_locale")

        locales = []
        _locales = d.pop("locales")
        for locales_item_data in _locales:
            locales_item = EmailMarketingCampaignTranslationsLocalesItem.from_dict(locales_item_data)

            locales.append(locales_item)

        started = d.pop("started")

        email_marketing_campaign_translate_result = cls(
            campaign_id=campaign_id,
            source_locale=source_locale,
            locales=locales,
            started=started,
        )

        email_marketing_campaign_translate_result.additional_properties = d
        return email_marketing_campaign_translate_result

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
