from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_campaign_translation_state import EmailMarketingCampaignTranslationState

T = TypeVar("T", bound="EmailMarketingCampaignTranslation")


@_attrs_define
class EmailMarketingCampaignTranslation:
    """
    Attributes:
        campaign_id (UUID):
        locale (str):
        state (EmailMarketingCampaignTranslationState):
        subject (str):
        subject_b (str):
        preheader (str):
        html (str):
        text (str):
        translated_at (datetime.datetime):
    """

    campaign_id: UUID
    locale: str
    state: EmailMarketingCampaignTranslationState
    subject: str
    subject_b: str
    preheader: str
    html: str
    text: str
    translated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign_id = str(self.campaign_id)

        locale = self.locale

        state = self.state.value

        subject = self.subject

        subject_b = self.subject_b

        preheader = self.preheader

        html = self.html

        text = self.text

        translated_at = self.translated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign_id": campaign_id,
                "locale": locale,
                "state": state,
                "subject": subject,
                "subject_b": subject_b,
                "preheader": preheader,
                "html": html,
                "text": text,
                "translated_at": translated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        campaign_id = UUID(d.pop("campaign_id"))

        locale = d.pop("locale")

        state = EmailMarketingCampaignTranslationState(d.pop("state"))

        subject = d.pop("subject")

        subject_b = d.pop("subject_b")

        preheader = d.pop("preheader")

        html = d.pop("html")

        text = d.pop("text")

        translated_at = datetime.datetime.fromisoformat(d.pop("translated_at"))

        email_marketing_campaign_translation = cls(
            campaign_id=campaign_id,
            locale=locale,
            state=state,
            subject=subject,
            subject_b=subject_b,
            preheader=preheader,
            html=html,
            text=text,
            translated_at=translated_at,
        )

        email_marketing_campaign_translation.additional_properties = d
        return email_marketing_campaign_translation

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
