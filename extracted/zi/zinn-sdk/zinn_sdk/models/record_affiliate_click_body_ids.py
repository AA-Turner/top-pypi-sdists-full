from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RecordAffiliateClickBodyIds")


@_attrs_define
class RecordAffiliateClickBodyIds:
    """AF-2-07: the publisher's own click ids on the visited URL. Only `subid1`, `subid2`, `subid3`, `aff_sub` and
    `irclickid` are kept, each only if it is 1 to 100 characters of `A-Z a-z 0-9 . _ ~ : -`; anything else is dropped.

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        record_affiliate_click_body_ids = cls()

        record_affiliate_click_body_ids.additional_properties = d
        return record_affiliate_click_body_ids

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> str:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
