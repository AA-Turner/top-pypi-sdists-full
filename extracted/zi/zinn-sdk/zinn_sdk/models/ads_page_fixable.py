from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_page_fixable_why import AdsPageFixableWhy

T = TypeVar("T", bound="AdsPageFixable")


@_attrs_define
class AdsPageFixable:
    """
    Attributes:
        finding_id (UUID):
        why (AdsPageFixableWhy):
        url (str):
        ad_group (str):
        words (list[str]):
    """

    finding_id: UUID
    why: AdsPageFixableWhy
    url: str
    ad_group: str
    words: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        finding_id = str(self.finding_id)

        why = self.why.value

        url = self.url

        ad_group = self.ad_group

        words = self.words

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "finding_id": finding_id,
                "why": why,
                "url": url,
                "ad_group": ad_group,
                "words": words,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        finding_id = UUID(d.pop("finding_id"))

        why = AdsPageFixableWhy(d.pop("why"))

        url = d.pop("url")

        ad_group = d.pop("ad_group")

        words = cast(list[str], d.pop("words"))

        ads_page_fixable = cls(
            finding_id=finding_id,
            why=why,
            url=url,
            ad_group=ad_group,
            words=words,
        )

        ads_page_fixable.additional_properties = d
        return ads_page_fixable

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
