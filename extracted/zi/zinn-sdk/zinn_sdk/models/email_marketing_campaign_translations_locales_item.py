from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_campaign_translations_locales_item_state import (
    EmailMarketingCampaignTranslationsLocalesItemState,
)

T = TypeVar("T", bound="EmailMarketingCampaignTranslationsLocalesItem")


@_attrs_define
class EmailMarketingCampaignTranslationsLocalesItem:
    """
    Attributes:
        locale (str):
        state (EmailMarketingCampaignTranslationsLocalesItemState):
        wanted (bool): Whether a subscribed contact of the list uses this language.
        translated_at (datetime.datetime | None):
    """

    locale: str
    state: EmailMarketingCampaignTranslationsLocalesItemState
    wanted: bool
    translated_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        state = self.state.value

        wanted = self.wanted

        translated_at: None | str
        if isinstance(self.translated_at, datetime.datetime):
            translated_at = self.translated_at.isoformat()
        else:
            translated_at = self.translated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "locale": locale,
                "state": state,
                "wanted": wanted,
                "translated_at": translated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        locale = d.pop("locale")

        state = EmailMarketingCampaignTranslationsLocalesItemState(d.pop("state"))

        wanted = d.pop("wanted")

        def _parse_translated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                translated_at_type_0 = datetime.datetime.fromisoformat(data)

                return translated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        translated_at = _parse_translated_at(d.pop("translated_at"))

        email_marketing_campaign_translations_locales_item = cls(
            locale=locale,
            state=state,
            wanted=wanted,
            translated_at=translated_at,
        )

        email_marketing_campaign_translations_locales_item.additional_properties = d
        return email_marketing_campaign_translations_locales_item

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
