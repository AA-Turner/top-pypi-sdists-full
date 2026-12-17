from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="StartPublicEmailFixBody")


@_attrs_define
class StartPublicEmailFixBody:
    """
    Attributes:
        old_email (str):
        new_email (str):
        site (str): One of the account's site names, e.g. example.com.
        locale (str | Unset):
        turnstile_token (str | Unset):
        website (str | Unset): Honeypot. Leave empty.
    """

    old_email: str
    new_email: str
    site: str
    locale: str | Unset = UNSET
    turnstile_token: str | Unset = UNSET
    website: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        old_email = self.old_email

        new_email = self.new_email

        site = self.site

        locale = self.locale

        turnstile_token = self.turnstile_token

        website = self.website

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "old_email": old_email,
                "new_email": new_email,
                "site": site,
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
        old_email = d.pop("old_email")

        new_email = d.pop("new_email")

        site = d.pop("site")

        locale = d.pop("locale", UNSET)

        turnstile_token = d.pop("turnstile_token", UNSET)

        website = d.pop("website", UNSET)

        start_public_email_fix_body = cls(
            old_email=old_email,
            new_email=new_email,
            site=site,
            locale=locale,
            turnstile_token=turnstile_token,
            website=website,
        )

        start_public_email_fix_body.additional_properties = d
        return start_public_email_fix_body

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
