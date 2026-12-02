from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsMatchingPageContent")


@_attrs_define
class AdsMatchingPageContent:
    """Empty until written. Every line restates the site's own page.

    Attributes:
        headline (str | Unset):
        intro (str | Unset):
        points (list[str] | Unset):
        cta_label (str | Unset):
        source_url (str | Unset):
    """

    headline: str | Unset = UNSET
    intro: str | Unset = UNSET
    points: list[str] | Unset = UNSET
    cta_label: str | Unset = UNSET
    source_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        headline = self.headline

        intro = self.intro

        points: list[str] | Unset = UNSET
        if not isinstance(self.points, Unset):
            points = self.points

        cta_label = self.cta_label

        source_url = self.source_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if headline is not UNSET:
            field_dict["headline"] = headline
        if intro is not UNSET:
            field_dict["intro"] = intro
        if points is not UNSET:
            field_dict["points"] = points
        if cta_label is not UNSET:
            field_dict["cta_label"] = cta_label
        if source_url is not UNSET:
            field_dict["source_url"] = source_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        headline = d.pop("headline", UNSET)

        intro = d.pop("intro", UNSET)

        points = cast(list[str], d.pop("points", UNSET))

        cta_label = d.pop("cta_label", UNSET)

        source_url = d.pop("source_url", UNSET)

        ads_matching_page_content = cls(
            headline=headline,
            intro=intro,
            points=points,
            cta_label=cta_label,
            source_url=source_url,
        )

        ads_matching_page_content.additional_properties = d
        return ads_matching_page_content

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
