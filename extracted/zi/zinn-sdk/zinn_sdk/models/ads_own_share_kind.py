from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_own_share_kind_top_item import AdsOwnShareKindTopItem


T = TypeVar("T", bound="AdsOwnShareKind")


@_attrs_define
class AdsOwnShareKind:
    """
    Attributes:
        count (int):
        top (list[AdsOwnShareKindTopItem]):
    """

    count: int
    top: list[AdsOwnShareKindTopItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        count = self.count

        top = []
        for top_item_data in self.top:
            top_item = top_item_data.to_dict()
            top.append(top_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "count": count,
                "top": top,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_own_share_kind_top_item import AdsOwnShareKindTopItem  # noqa: PLC0415

        d = dict(src_dict)
        count = d.pop("count")

        top = []
        _top = d.pop("top")
        for top_item_data in _top:
            top_item = AdsOwnShareKindTopItem.from_dict(top_item_data)

            top.append(top_item)

        ads_own_share_kind = cls(
            count=count,
            top=top,
        )

        ads_own_share_kind.additional_properties = d
        return ads_own_share_kind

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
