from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_notice_match_items_item_kind import AdsNoticeMatchItemsItemKind
from ..models.ads_notice_match_items_item_why import AdsNoticeMatchItemsItemWhy

T = TypeVar("T", bound="AdsNoticeMatchItemsItem")


@_attrs_define
class AdsNoticeMatchItemsItem:
    """
    Attributes:
        kind (AdsNoticeMatchItemsItemKind):
        id (str):
        name (str):
        why (AdsNoticeMatchItemsItemWhy):
    """

    kind: AdsNoticeMatchItemsItemKind
    id: str
    name: str
    why: AdsNoticeMatchItemsItemWhy
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        id = self.id

        name = self.name

        why = self.why.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "id": id,
                "name": name,
                "why": why,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AdsNoticeMatchItemsItemKind(d.pop("kind"))

        id = d.pop("id")

        name = d.pop("name")

        why = AdsNoticeMatchItemsItemWhy(d.pop("why"))

        ads_notice_match_items_item = cls(
            kind=kind,
            id=id,
            name=name,
            why=why,
        )

        ads_notice_match_items_item.additional_properties = d
        return ads_notice_match_items_item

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
