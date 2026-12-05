from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="LeadsPrivacyRequest")


@_attrs_define
class LeadsPrivacyRequest:
    """
    Attributes:
        email (str): The address the request is about.
        locale (str | Unset): The language of the access mail (access request only).
        turnstile_token (None | str | Unset):
        website (str | Unset): Honeypot. Leave empty.
    """

    email: str
    locale: str | Unset = UNSET
    turnstile_token: None | str | Unset = UNSET
    website: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        locale = self.locale

        turnstile_token: None | str | Unset
        if isinstance(self.turnstile_token, Unset):
            turnstile_token = UNSET
        else:
            turnstile_token = self.turnstile_token

        website = self.website

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale
        if turnstile_token is not UNSET:
            field_dict["turnstile_token"] = turnstile_token
        if website is not UNSET:
            field_dict["website"] = website

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        locale = d.pop("locale", UNSET)

        def _parse_turnstile_token(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        turnstile_token = _parse_turnstile_token(d.pop("turnstile_token", UNSET))

        website = d.pop("website", UNSET)

        leads_privacy_request = cls(
            email=email,
            locale=locale,
            turnstile_token=turnstile_token,
            website=website,
        )

        leads_privacy_request.additional_properties = d
        return leads_privacy_request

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
