from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_social_accounts_item_levers_item_lever import AdsSocialAccountsItemLeversItemLever
from ..models.ads_social_accounts_item_levers_item_state import AdsSocialAccountsItemLeversItemState

T = TypeVar("T", bound="AdsSocialAccountsItemLeversItem")


@_attrs_define
class AdsSocialAccountsItemLeversItem:
    """
    Attributes:
        lever (AdsSocialAccountsItemLeversItemLever):
        state (AdsSocialAccountsItemLeversItemState):
        where (str):
    """

    lever: AdsSocialAccountsItemLeversItemLever
    state: AdsSocialAccountsItemLeversItemState
    where: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        lever = self.lever.value

        state = self.state.value

        where = self.where

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "lever": lever,
                "state": state,
                "where": where,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        lever = AdsSocialAccountsItemLeversItemLever(d.pop("lever"))

        state = AdsSocialAccountsItemLeversItemState(d.pop("state"))

        where = d.pop("where")

        ads_social_accounts_item_levers_item = cls(
            lever=lever,
            state=state,
            where=where,
        )

        ads_social_accounts_item_levers_item.additional_properties = d
        return ads_social_accounts_item_levers_item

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
