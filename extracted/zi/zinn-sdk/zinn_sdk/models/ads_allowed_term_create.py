from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsAllowedTermCreate")


@_attrs_define
class AdsAllowedTermCreate:
    """
    Attributes:
        ad_group_id (str):
        term (str):
        ad_group_name (str | Unset):
    """

    ad_group_id: str
    term: str
    ad_group_name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ad_group_id = self.ad_group_id

        term = self.term

        ad_group_name = self.ad_group_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ad_group_id": ad_group_id,
                "term": term,
            }
        )
        if ad_group_name is not UNSET:
            field_dict["ad_group_name"] = ad_group_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ad_group_id = d.pop("ad_group_id")

        term = d.pop("term")

        ad_group_name = d.pop("ad_group_name", UNSET)

        ads_allowed_term_create = cls(
            ad_group_id=ad_group_id,
            term=term,
            ad_group_name=ad_group_name,
        )

        ads_allowed_term_create.additional_properties = d
        return ads_allowed_term_create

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
