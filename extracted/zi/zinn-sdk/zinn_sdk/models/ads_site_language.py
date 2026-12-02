from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_site_language_sources_item import AdsSiteLanguageSourcesItem
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsSiteLanguage")


@_attrs_define
class AdsSiteLanguage:
    """One language of the customer's website (za-106) and its own address.

    Attributes:
        code (str): Google's language code (fr, pt, iw, zh_CN).
        url (str | Unset): The address of the site in that language.
        sources (list[AdsSiteLanguageSourcesItem] | Unset): Where it was found (html_lang, hreflang, locale_url).
            Detected rows only.
    """

    code: str
    url: str | Unset = UNSET
    sources: list[AdsSiteLanguageSourcesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        url = self.url

        sources: list[str] | Unset = UNSET
        if not isinstance(self.sources, Unset):
            sources = []
            for sources_item_data in self.sources:
                sources_item = sources_item_data.value
                sources.append(sources_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
            }
        )
        if url is not UNSET:
            field_dict["url"] = url
        if sources is not UNSET:
            field_dict["sources"] = sources

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        url = d.pop("url", UNSET)

        _sources = d.pop("sources", UNSET)
        sources: list[AdsSiteLanguageSourcesItem] | Unset = UNSET
        if _sources is not UNSET:
            sources = []
            for sources_item_data in _sources:
                sources_item = AdsSiteLanguageSourcesItem(sources_item_data)

                sources.append(sources_item)

        ads_site_language = cls(
            code=code,
            url=url,
            sources=sources,
        )

        ads_site_language.additional_properties = d
        return ads_site_language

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
