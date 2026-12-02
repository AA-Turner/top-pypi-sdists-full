from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="NotificationPhoneStateAvailability")


@_attrs_define
class NotificationPhoneStateAvailability:
    """
    Attributes:
        sms (bool):
        whatsapp (bool):
        countries (list[str]):
        white_label (bool):
        whatsapp_fallback_languages (list[str]): Base language codes WhatsApp has no template language for. A WhatsApp
            alert for a person whose language is one of these is sent by SMS in their own language instead.
    """

    sms: bool
    whatsapp: bool
    countries: list[str]
    white_label: bool
    whatsapp_fallback_languages: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sms = self.sms

        whatsapp = self.whatsapp

        countries = self.countries

        white_label = self.white_label

        whatsapp_fallback_languages = self.whatsapp_fallback_languages

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sms": sms,
                "whatsapp": whatsapp,
                "countries": countries,
                "white_label": white_label,
                "whatsapp_fallback_languages": whatsapp_fallback_languages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sms = d.pop("sms")

        whatsapp = d.pop("whatsapp")

        countries = cast(list[str], d.pop("countries"))

        white_label = d.pop("white_label")

        whatsapp_fallback_languages = cast(list[str], d.pop("whatsapp_fallback_languages"))

        notification_phone_state_availability = cls(
            sms=sms,
            whatsapp=whatsapp,
            countries=countries,
            white_label=white_label,
            whatsapp_fallback_languages=whatsapp_fallback_languages,
        )

        notification_phone_state_availability.additional_properties = d
        return notification_phone_state_availability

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
