from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SubmitSeoPressReleaseBriefBody")


@_attrs_define
class SubmitSeoPressReleaseBriefBody:
    """
    Attributes:
        news (str):
        keywords (list[str]):
        target_url (str):
        company (str):
        language (str | Unset):  Example: en.
        contact (str | Unset):
    """

    news: str
    keywords: list[str]
    target_url: str
    company: str
    language: str | Unset = UNSET
    contact: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        news = self.news

        keywords = self.keywords

        target_url = self.target_url

        company = self.company

        language = self.language

        contact = self.contact

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "news": news,
                "keywords": keywords,
                "target_url": target_url,
                "company": company,
            }
        )
        if language is not UNSET:
            field_dict["language"] = language
        if contact is not UNSET:
            field_dict["contact"] = contact

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        news = d.pop("news")

        keywords = cast(list[str], d.pop("keywords"))

        target_url = d.pop("target_url")

        company = d.pop("company")

        language = d.pop("language", UNSET)

        contact = d.pop("contact", UNSET)

        submit_seo_press_release_brief_body = cls(
            news=news,
            keywords=keywords,
            target_url=target_url,
            company=company,
            language=language,
            contact=contact,
        )

        submit_seo_press_release_brief_body.additional_properties = d
        return submit_seo_press_release_brief_body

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
