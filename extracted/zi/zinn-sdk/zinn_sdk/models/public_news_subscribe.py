from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_news_subscribe_source import PublicNewsSubscribeSource
from ..models.public_news_subscribe_wording_version import PublicNewsSubscribeWordingVersion
from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicNewsSubscribe")


@_attrs_define
class PublicNewsSubscribe:
    """
    Attributes:
        email (str):
        wording_version (PublicNewsSubscribeWordingVersion):
        locale (str | Unset):
        source (PublicNewsSubscribeSource | Unset):
        source_page (str | Unset):
        turnstile_token (str | Unset):
        website_confirm (str | Unset): The honeypot - a person leaves it empty.
    """

    email: str
    wording_version: PublicNewsSubscribeWordingVersion
    locale: str | Unset = UNSET
    source: PublicNewsSubscribeSource | Unset = UNSET
    source_page: str | Unset = UNSET
    turnstile_token: str | Unset = UNSET
    website_confirm: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        wording_version = self.wording_version.value

        locale = self.locale

        source: str | Unset = UNSET
        if not isinstance(self.source, Unset):
            source = self.source.value

        source_page = self.source_page

        turnstile_token = self.turnstile_token

        website_confirm = self.website_confirm

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "wording_version": wording_version,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale
        if source is not UNSET:
            field_dict["source"] = source
        if source_page is not UNSET:
            field_dict["source_page"] = source_page
        if turnstile_token is not UNSET:
            field_dict["turnstile_token"] = turnstile_token
        if website_confirm is not UNSET:
            field_dict["website_confirm"] = website_confirm

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        wording_version = PublicNewsSubscribeWordingVersion(d.pop("wording_version"))

        locale = d.pop("locale", UNSET)

        _source = d.pop("source", UNSET)
        source: PublicNewsSubscribeSource | Unset
        if isinstance(_source, Unset):
            source = UNSET
        else:
            source = PublicNewsSubscribeSource(_source)

        source_page = d.pop("source_page", UNSET)

        turnstile_token = d.pop("turnstile_token", UNSET)

        website_confirm = d.pop("website_confirm", UNSET)

        public_news_subscribe = cls(
            email=email,
            wording_version=wording_version,
            locale=locale,
            source=source,
            source_page=source_page,
            turnstile_token=turnstile_token,
            website_confirm=website_confirm,
        )

        public_news_subscribe.additional_properties = d
        return public_news_subscribe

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
