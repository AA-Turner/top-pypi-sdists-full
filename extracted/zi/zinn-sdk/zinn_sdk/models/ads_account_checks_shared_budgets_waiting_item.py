from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAccountChecksSharedBudgetsWaitingItem")


@_attrs_define
class AdsAccountChecksSharedBudgetsWaitingItem:
    """
    Attributes:
        suggestion_id (UUID):
        budget_name (str):
        shared_micros (int):
        campaigns (list[str]):
    """

    suggestion_id: UUID
    budget_name: str
    shared_micros: int
    campaigns: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        suggestion_id = str(self.suggestion_id)

        budget_name = self.budget_name

        shared_micros = self.shared_micros

        campaigns = self.campaigns

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "suggestion_id": suggestion_id,
                "budget_name": budget_name,
                "shared_micros": shared_micros,
                "campaigns": campaigns,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        suggestion_id = UUID(d.pop("suggestion_id"))

        budget_name = d.pop("budget_name")

        shared_micros = d.pop("shared_micros")

        campaigns = cast(list[str], d.pop("campaigns"))

        ads_account_checks_shared_budgets_waiting_item = cls(
            suggestion_id=suggestion_id,
            budget_name=budget_name,
            shared_micros=shared_micros,
            campaigns=campaigns,
        )

        ads_account_checks_shared_budgets_waiting_item.additional_properties = d
        return ads_account_checks_shared_budgets_waiting_item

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
