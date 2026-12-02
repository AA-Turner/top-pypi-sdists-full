from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAccountChecksSharedBudgetsMovedItem")


@_attrs_define
class AdsAccountChecksSharedBudgetsMovedItem:
    """
    Attributes:
        campaign (str):
        from_budget_name (str):
        to_micros (int):
    """

    campaign: str
    from_budget_name: str
    to_micros: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        campaign = self.campaign

        from_budget_name = self.from_budget_name

        to_micros = self.to_micros

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "campaign": campaign,
                "from_budget_name": from_budget_name,
                "to_micros": to_micros,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        campaign = d.pop("campaign")

        from_budget_name = d.pop("from_budget_name")

        to_micros = d.pop("to_micros")

        ads_account_checks_shared_budgets_moved_item = cls(
            campaign=campaign,
            from_budget_name=from_budget_name,
            to_micros=to_micros,
        )

        ads_account_checks_shared_budgets_moved_item.additional_properties = d
        return ads_account_checks_shared_budgets_moved_item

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
