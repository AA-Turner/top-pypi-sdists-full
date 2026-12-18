from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_news_preferences_envelope_data_status import PublicNewsPreferencesEnvelopeDataStatus

T = TypeVar("T", bound="PublicNewsPreferencesEnvelopeData")


@_attrs_define
class PublicNewsPreferencesEnvelopeData:
    """
    Attributes:
        email (str): The address, masked (`r***@example.com`).
        status (PublicNewsPreferencesEnvelopeDataStatus):
        locale (str):
    """

    email: str
    status: PublicNewsPreferencesEnvelopeDataStatus
    locale: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        status = self.status.value

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "status": status,
                "locale": locale,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        status = PublicNewsPreferencesEnvelopeDataStatus(d.pop("status"))

        locale = d.pop("locale")

        public_news_preferences_envelope_data = cls(
            email=email,
            status=status,
            locale=locale,
        )

        public_news_preferences_envelope_data.additional_properties = d
        return public_news_preferences_envelope_data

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
