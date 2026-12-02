from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsNetworkNoticeWrite")


@_attrs_define
class AdsNetworkNoticeWrite:
    """All fields required on create (except `active`); any subset on edit.

    Attributes:
        slug (str | Unset):
        platform (str | Unset):
        effective_on (datetime.date | Unset):
        source_url (str | Unset):
        title (str | Unset):
        summary (str | Unset):
        advice (str | Unset):
        detector (str | Unset):
        active (bool | Unset):
    """

    slug: str | Unset = UNSET
    platform: str | Unset = UNSET
    effective_on: datetime.date | Unset = UNSET
    source_url: str | Unset = UNSET
    title: str | Unset = UNSET
    summary: str | Unset = UNSET
    advice: str | Unset = UNSET
    detector: str | Unset = UNSET
    active: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        platform = self.platform

        effective_on: str | Unset = UNSET
        if not isinstance(self.effective_on, Unset):
            effective_on = self.effective_on.isoformat()

        source_url = self.source_url

        title = self.title

        summary = self.summary

        advice = self.advice

        detector = self.detector

        active = self.active

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if slug is not UNSET:
            field_dict["slug"] = slug
        if platform is not UNSET:
            field_dict["platform"] = platform
        if effective_on is not UNSET:
            field_dict["effective_on"] = effective_on
        if source_url is not UNSET:
            field_dict["source_url"] = source_url
        if title is not UNSET:
            field_dict["title"] = title
        if summary is not UNSET:
            field_dict["summary"] = summary
        if advice is not UNSET:
            field_dict["advice"] = advice
        if detector is not UNSET:
            field_dict["detector"] = detector
        if active is not UNSET:
            field_dict["active"] = active

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug", UNSET)

        platform = d.pop("platform", UNSET)

        _effective_on = d.pop("effective_on", UNSET)
        effective_on: datetime.date | Unset
        if isinstance(_effective_on, Unset):
            effective_on = UNSET
        else:
            effective_on = datetime.date.fromisoformat(_effective_on)

        source_url = d.pop("source_url", UNSET)

        title = d.pop("title", UNSET)

        summary = d.pop("summary", UNSET)

        advice = d.pop("advice", UNSET)

        detector = d.pop("detector", UNSET)

        active = d.pop("active", UNSET)

        ads_network_notice_write = cls(
            slug=slug,
            platform=platform,
            effective_on=effective_on,
            source_url=source_url,
            title=title,
            summary=summary,
            advice=advice,
            detector=detector,
            active=active,
        )

        ads_network_notice_write.additional_properties = d
        return ads_network_notice_write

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
