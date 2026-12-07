from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteModeSignup")


@_attrs_define
class SiteModeSignup:
    """
    Attributes:
        id (UUID):
        email (str):
        locale (str): The page language the visitor signed up in.
        consent_text (str): The exact consent wording the visitor ticked.
        consented_at (datetime.datetime):
    """

    id: UUID
    email: str
    locale: str
    consent_text: str
    consented_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        locale = self.locale

        consent_text = self.consent_text

        consented_at = self.consented_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "locale": locale,
                "consent_text": consent_text,
                "consented_at": consented_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        locale = d.pop("locale")

        consent_text = d.pop("consent_text")

        consented_at = datetime.datetime.fromisoformat(d.pop("consented_at"))

        site_mode_signup = cls(
            id=id,
            email=email,
            locale=locale,
            consent_text=consent_text,
            consented_at=consented_at,
        )

        site_mode_signup.additional_properties = d
        return site_mode_signup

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
