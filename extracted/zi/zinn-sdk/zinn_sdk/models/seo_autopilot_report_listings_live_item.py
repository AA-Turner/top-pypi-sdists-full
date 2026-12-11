from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAutopilotReportListingsLiveItem")


@_attrs_define
class SeoAutopilotReportListingsLiveItem:
    """
    Attributes:
        source_domain (str):
        source_name (str):
        listing_url (str):
        nap_score (int | None):
    """

    source_domain: str
    source_name: str
    listing_url: str
    nap_score: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source_domain = self.source_domain

        source_name = self.source_name

        listing_url = self.listing_url

        nap_score: int | None
        nap_score = self.nap_score

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source_domain": source_domain,
                "source_name": source_name,
                "listing_url": listing_url,
                "nap_score": nap_score,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source_domain = d.pop("source_domain")

        source_name = d.pop("source_name")

        listing_url = d.pop("listing_url")

        def _parse_nap_score(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        nap_score = _parse_nap_score(d.pop("nap_score"))

        seo_autopilot_report_listings_live_item = cls(
            source_domain=source_domain,
            source_name=source_name,
            listing_url=listing_url,
            nap_score=nap_score,
        )

        seo_autopilot_report_listings_live_item.additional_properties = d
        return seo_autopilot_report_listings_live_item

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
