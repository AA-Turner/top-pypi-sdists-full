from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsMatchingPageFactsItem")


@_attrs_define
class AdsMatchingPageFactsItem:
    """
    Attributes:
        quote (str):
        source_url (str):
        read_on (datetime.date):
        language (str):
    """

    quote: str
    source_url: str
    read_on: datetime.date
    language: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        quote = self.quote

        source_url = self.source_url

        read_on = self.read_on.isoformat()

        language = self.language

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "quote": quote,
                "source_url": source_url,
                "read_on": read_on,
                "language": language,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        quote = d.pop("quote")

        source_url = d.pop("source_url")

        read_on = datetime.date.fromisoformat(d.pop("read_on"))

        language = d.pop("language")

        ads_matching_page_facts_item = cls(
            quote=quote,
            source_url=source_url,
            read_on=read_on,
            language=language,
        )

        ads_matching_page_facts_item.additional_properties = d
        return ads_matching_page_facts_item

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
