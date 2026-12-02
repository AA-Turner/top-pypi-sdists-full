from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GetMarketplaceListingNdaResponse200NdaType0")


@_attrs_define
class GetMarketplaceListingNdaResponse200NdaType0:
    """
    Attributes:
        version (int):
        locale (str):
        paragraphs (list[str]):
        source_sha256 (str): SHA-256 of the English text.
        shown_sha256 (str): SHA-256 of the text shown.
    """

    version: int
    locale: str
    paragraphs: list[str]
    source_sha256: str
    shown_sha256: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        locale = self.locale

        paragraphs = self.paragraphs

        source_sha256 = self.source_sha256

        shown_sha256 = self.shown_sha256

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "locale": locale,
                "paragraphs": paragraphs,
                "source_sha256": source_sha256,
                "shown_sha256": shown_sha256,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version")

        locale = d.pop("locale")

        paragraphs = cast(list[str], d.pop("paragraphs"))

        source_sha256 = d.pop("source_sha256")

        shown_sha256 = d.pop("shown_sha256")

        get_marketplace_listing_nda_response_200_nda_type_0 = cls(
            version=version,
            locale=locale,
            paragraphs=paragraphs,
            source_sha256=source_sha256,
            shown_sha256=shown_sha256,
        )

        get_marketplace_listing_nda_response_200_nda_type_0.additional_properties = d
        return get_marketplace_listing_nda_response_200_nda_type_0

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
