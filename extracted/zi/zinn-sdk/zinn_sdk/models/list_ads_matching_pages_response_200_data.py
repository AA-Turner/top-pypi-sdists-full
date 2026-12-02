from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_matching_page import AdsMatchingPage


T = TypeVar("T", bound="ListAdsMatchingPagesResponse200Data")


@_attrs_define
class ListAdsMatchingPagesResponse200Data:
    """
    Attributes:
        pages (list[AdsMatchingPage]):
        history (list[AdsMatchingPage]):
    """

    pages: list[AdsMatchingPage]
    history: list[AdsMatchingPage]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        pages = []
        for pages_item_data in self.pages:
            pages_item = pages_item_data.to_dict()
            pages.append(pages_item)

        history = []
        for history_item_data in self.history:
            history_item = history_item_data.to_dict()
            history.append(history_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pages": pages,
                "history": history,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_matching_page import AdsMatchingPage  # noqa: PLC0415

        d = dict(src_dict)
        pages = []
        _pages = d.pop("pages")
        for pages_item_data in _pages:
            pages_item = AdsMatchingPage.from_dict(pages_item_data)

            pages.append(pages_item)

        history = []
        _history = d.pop("history")
        for history_item_data in _history:
            history_item = AdsMatchingPage.from_dict(history_item_data)

            history.append(history_item)

        list_ads_matching_pages_response_200_data = cls(
            pages=pages,
            history=history,
        )

        list_ads_matching_pages_response_200_data.additional_properties = d
        return list_ads_matching_pages_response_200_data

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
