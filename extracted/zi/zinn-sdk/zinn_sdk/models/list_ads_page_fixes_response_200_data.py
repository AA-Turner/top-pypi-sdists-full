from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_page_fix import AdsPageFix
    from ..models.ads_page_fixable import AdsPageFixable


T = TypeVar("T", bound="ListAdsPageFixesResponse200Data")


@_attrs_define
class ListAdsPageFixesResponse200Data:
    """
    Attributes:
        fixable (list[AdsPageFixable]): Open landing-page findings a fix can be written for now (editable reason, a page
            file on a site hosted with us, no open fix).
        fixes (list[AdsPageFix]):
        history (list[AdsPageFix]):
    """

    fixable: list[AdsPageFixable]
    fixes: list[AdsPageFix]
    history: list[AdsPageFix]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fixable = []
        for fixable_item_data in self.fixable:
            fixable_item = fixable_item_data.to_dict()
            fixable.append(fixable_item)

        fixes = []
        for fixes_item_data in self.fixes:
            fixes_item = fixes_item_data.to_dict()
            fixes.append(fixes_item)

        history = []
        for history_item_data in self.history:
            history_item = history_item_data.to_dict()
            history.append(history_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fixable": fixable,
                "fixes": fixes,
                "history": history,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_page_fix import AdsPageFix  # noqa: PLC0415
        from ..models.ads_page_fixable import AdsPageFixable  # noqa: PLC0415

        d = dict(src_dict)
        fixable = []
        _fixable = d.pop("fixable")
        for fixable_item_data in _fixable:
            fixable_item = AdsPageFixable.from_dict(fixable_item_data)

            fixable.append(fixable_item)

        fixes = []
        _fixes = d.pop("fixes")
        for fixes_item_data in _fixes:
            fixes_item = AdsPageFix.from_dict(fixes_item_data)

            fixes.append(fixes_item)

        history = []
        _history = d.pop("history")
        for history_item_data in _history:
            history_item = AdsPageFix.from_dict(history_item_data)

            history.append(history_item)

        list_ads_page_fixes_response_200_data = cls(
            fixable=fixable,
            fixes=fixes,
            history=history,
        )

        list_ads_page_fixes_response_200_data.additional_properties = d
        return list_ads_page_fixes_response_200_data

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
