from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_page_fix import AdsPageFix


T = TypeVar("T", bound="DiscardAdsPageFixResponse200")


@_attrs_define
class DiscardAdsPageFixResponse200:
    """
    Attributes:
        data (AdsPageFix): za-210 (docs/1006 §111): a landing-page fix applied on a page hosted with us — the text
            edits, the page file, its state, and the before/after measurement (landing-page Quality Score part and first-
            party outcomes, 14 days each side).
    """

    data: AdsPageFix
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_page_fix import AdsPageFix  # noqa: PLC0415

        d = dict(src_dict)
        data = AdsPageFix.from_dict(d.pop("data"))

        discard_ads_page_fix_response_200 = cls(
            data=data,
        )

        discard_ads_page_fix_response_200.additional_properties = d
        return discard_ads_page_fix_response_200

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
