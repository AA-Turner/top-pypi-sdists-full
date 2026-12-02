from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsNetworkNotice")


@_attrs_define
class AdsNetworkNotice:
    """
    Attributes:
        id (UUID):
        slug (str):
        platform (str):
        effective_on (datetime.date):
        source_url (str):
        title (str):
        summary (str):
        advice (str):
        detector (str):
        active (bool):
    """

    id: UUID
    slug: str
    platform: str
    effective_on: datetime.date
    source_url: str
    title: str
    summary: str
    advice: str
    detector: str
    active: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        slug = self.slug

        platform = self.platform

        effective_on = self.effective_on.isoformat()

        source_url = self.source_url

        title = self.title

        summary = self.summary

        advice = self.advice

        detector = self.detector

        active = self.active

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "slug": slug,
                "platform": platform,
                "effective_on": effective_on,
                "source_url": source_url,
                "title": title,
                "summary": summary,
                "advice": advice,
                "detector": detector,
                "active": active,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        slug = d.pop("slug")

        platform = d.pop("platform")

        effective_on = datetime.date.fromisoformat(d.pop("effective_on"))

        source_url = d.pop("source_url")

        title = d.pop("title")

        summary = d.pop("summary")

        advice = d.pop("advice")

        detector = d.pop("detector")

        active = d.pop("active")

        ads_network_notice = cls(
            id=id,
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

        ads_network_notice.additional_properties = d
        return ads_network_notice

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
