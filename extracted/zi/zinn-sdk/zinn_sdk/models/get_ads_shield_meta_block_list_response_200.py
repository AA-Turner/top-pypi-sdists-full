from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_ads_shield_meta_block_list_response_200_why_not_applied import (
    GetAdsShieldMetaBlockListResponse200WhyNotApplied,
)

T = TypeVar("T", bound="GetAdsShieldMetaBlockListResponse200")


@_attrs_define
class GetAdsShieldMetaBlockListResponse200:
    """
    Attributes:
        connection_id (UUID):
        urls (list[str]):
        count (int):
        applied_by_zinn (bool):
        why_not_applied (GetAdsShieldMetaBlockListResponse200WhyNotApplied):
    """

    connection_id: UUID
    urls: list[str]
    count: int
    applied_by_zinn: bool
    why_not_applied: GetAdsShieldMetaBlockListResponse200WhyNotApplied
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        urls = self.urls

        count = self.count

        applied_by_zinn = self.applied_by_zinn

        why_not_applied = self.why_not_applied.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "urls": urls,
                "count": count,
                "applied_by_zinn": applied_by_zinn,
                "why_not_applied": why_not_applied,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        urls = cast(list[str], d.pop("urls"))

        count = d.pop("count")

        applied_by_zinn = d.pop("applied_by_zinn")

        why_not_applied = GetAdsShieldMetaBlockListResponse200WhyNotApplied(d.pop("why_not_applied"))

        get_ads_shield_meta_block_list_response_200 = cls(
            connection_id=connection_id,
            urls=urls,
            count=count,
            applied_by_zinn=applied_by_zinn,
            why_not_applied=why_not_applied,
        )

        get_ads_shield_meta_block_list_response_200.additional_properties = d
        return get_ads_shield_meta_block_list_response_200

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
