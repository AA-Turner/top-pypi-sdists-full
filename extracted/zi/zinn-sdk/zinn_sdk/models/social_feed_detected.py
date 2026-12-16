from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_feed_detected_sources_item import SocialFeedDetectedSourcesItem


T = TypeVar("T", bound="SocialFeedDetected")


@_attrs_define
class SocialFeedDetected:
    """
    Attributes:
        site_url (str):
        sources (list[SocialFeedDetectedSourcesItem]):
    """

    site_url: str
    sources: list[SocialFeedDetectedSourcesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_url = self.site_url

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.to_dict()
            sources.append(sources_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_url": site_url,
                "sources": sources,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_feed_detected_sources_item import SocialFeedDetectedSourcesItem  # noqa: PLC0415

        d = dict(src_dict)
        site_url = d.pop("site_url")

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = SocialFeedDetectedSourcesItem.from_dict(sources_item_data)

            sources.append(sources_item)

        social_feed_detected = cls(
            site_url=site_url,
            sources=sources,
        )

        social_feed_detected.additional_properties = d
        return social_feed_detected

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
