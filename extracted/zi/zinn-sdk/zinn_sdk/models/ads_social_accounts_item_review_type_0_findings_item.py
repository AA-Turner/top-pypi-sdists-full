from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_social_accounts_item_review_type_0_findings_item_lever import (
    AdsSocialAccountsItemReviewType0FindingsItemLever,
)

T = TypeVar("T", bound="AdsSocialAccountsItemReviewType0FindingsItem")


@_attrs_define
class AdsSocialAccountsItemReviewType0FindingsItem:
    """
    Attributes:
        lever (AdsSocialAccountsItemReviewType0FindingsItemLever):
        id (str):
        name (str):
        cost_micros (int):
        clicks (int):
    """

    lever: AdsSocialAccountsItemReviewType0FindingsItemLever
    id: str
    name: str
    cost_micros: int
    clicks: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        lever = self.lever.value

        id = self.id

        name = self.name

        cost_micros = self.cost_micros

        clicks = self.clicks

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "lever": lever,
                "id": id,
                "name": name,
                "cost_micros": cost_micros,
                "clicks": clicks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        lever = AdsSocialAccountsItemReviewType0FindingsItemLever(d.pop("lever"))

        id = d.pop("id")

        name = d.pop("name")

        cost_micros = d.pop("cost_micros")

        clicks = d.pop("clicks")

        ads_social_accounts_item_review_type_0_findings_item = cls(
            lever=lever,
            id=id,
            name=name,
            cost_micros=cost_micros,
            clicks=clicks,
        )

        ads_social_accounts_item_review_type_0_findings_item.additional_properties = d
        return ads_social_accounts_item_review_type_0_findings_item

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
