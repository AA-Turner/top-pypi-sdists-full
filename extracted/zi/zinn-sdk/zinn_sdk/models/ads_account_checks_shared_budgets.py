from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_account_checks_shared_budgets_moved_item import AdsAccountChecksSharedBudgetsMovedItem
    from ..models.ads_account_checks_shared_budgets_waiting_item import AdsAccountChecksSharedBudgetsWaitingItem


T = TypeVar("T", bound="AdsAccountChecksSharedBudgets")


@_attrs_define
class AdsAccountChecksSharedBudgets:
    """
    Attributes:
        moved (list[AdsAccountChecksSharedBudgetsMovedItem]):
        waiting (list[AdsAccountChecksSharedBudgetsWaitingItem]):
        refused (list[str]):
    """

    moved: list[AdsAccountChecksSharedBudgetsMovedItem]
    waiting: list[AdsAccountChecksSharedBudgetsWaitingItem]
    refused: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        moved = []
        for moved_item_data in self.moved:
            moved_item = moved_item_data.to_dict()
            moved.append(moved_item)

        waiting = []
        for waiting_item_data in self.waiting:
            waiting_item = waiting_item_data.to_dict()
            waiting.append(waiting_item)

        refused = self.refused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "moved": moved,
                "waiting": waiting,
                "refused": refused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_account_checks_shared_budgets_moved_item import AdsAccountChecksSharedBudgetsMovedItem  # noqa: PLC0415
        from ..models.ads_account_checks_shared_budgets_waiting_item import AdsAccountChecksSharedBudgetsWaitingItem  # noqa: PLC0415

        d = dict(src_dict)
        moved = []
        _moved = d.pop("moved")
        for moved_item_data in _moved:
            moved_item = AdsAccountChecksSharedBudgetsMovedItem.from_dict(moved_item_data)

            moved.append(moved_item)

        waiting = []
        _waiting = d.pop("waiting")
        for waiting_item_data in _waiting:
            waiting_item = AdsAccountChecksSharedBudgetsWaitingItem.from_dict(waiting_item_data)

            waiting.append(waiting_item)

        refused = cast(list[str], d.pop("refused"))

        ads_account_checks_shared_budgets = cls(
            moved=moved,
            waiting=waiting,
            refused=refused,
        )

        ads_account_checks_shared_budgets.additional_properties = d
        return ads_account_checks_shared_budgets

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
