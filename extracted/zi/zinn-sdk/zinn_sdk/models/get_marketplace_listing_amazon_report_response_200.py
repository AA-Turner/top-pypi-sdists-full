from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_marketplace_listing_amazon_report_response_200_supported_languages_item import (
    GetMarketplaceListingAmazonReportResponse200SupportedLanguagesItem,
)

if TYPE_CHECKING:
    from ..models.get_marketplace_listing_amazon_report_response_200_current_type_0 import (
        GetMarketplaceListingAmazonReportResponse200CurrentType0,
    )


T = TypeVar("T", bound="GetMarketplaceListingAmazonReportResponse200")


@_attrs_define
class GetMarketplaceListingAmazonReportResponse200:
    """
    Attributes:
        available (bool):
        current (GetMarketplaceListingAmazonReportResponse200CurrentType0 | None):
        supported_languages (list[GetMarketplaceListingAmazonReportResponse200SupportedLanguagesItem]):
        max_bytes (int):
    """

    available: bool
    current: GetMarketplaceListingAmazonReportResponse200CurrentType0 | None
    supported_languages: list[GetMarketplaceListingAmazonReportResponse200SupportedLanguagesItem]
    max_bytes: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.get_marketplace_listing_amazon_report_response_200_current_type_0 import (
            GetMarketplaceListingAmazonReportResponse200CurrentType0,  # noqa: PLC0415
        )

        available = self.available

        current: dict[str, Any] | None
        if isinstance(self.current, GetMarketplaceListingAmazonReportResponse200CurrentType0):
            current = self.current.to_dict()
        else:
            current = self.current

        supported_languages = []
        for supported_languages_item_data in self.supported_languages:
            supported_languages_item = supported_languages_item_data.value
            supported_languages.append(supported_languages_item)

        max_bytes = self.max_bytes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "current": current,
                "supported_languages": supported_languages,
                "max_bytes": max_bytes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_marketplace_listing_amazon_report_response_200_current_type_0 import (
            GetMarketplaceListingAmazonReportResponse200CurrentType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        available = d.pop("available")

        def _parse_current(data: object) -> GetMarketplaceListingAmazonReportResponse200CurrentType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                current_type_0 = GetMarketplaceListingAmazonReportResponse200CurrentType0.from_dict(data)

                return current_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(GetMarketplaceListingAmazonReportResponse200CurrentType0 | None, data)

        current = _parse_current(d.pop("current"))

        supported_languages = []
        _supported_languages = d.pop("supported_languages")
        for supported_languages_item_data in _supported_languages:
            supported_languages_item = GetMarketplaceListingAmazonReportResponse200SupportedLanguagesItem(
                supported_languages_item_data
            )

            supported_languages.append(supported_languages_item)

        max_bytes = d.pop("max_bytes")

        get_marketplace_listing_amazon_report_response_200 = cls(
            available=available,
            current=current,
            supported_languages=supported_languages,
            max_bytes=max_bytes,
        )

        get_marketplace_listing_amazon_report_response_200.additional_properties = d
        return get_marketplace_listing_amazon_report_response_200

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
