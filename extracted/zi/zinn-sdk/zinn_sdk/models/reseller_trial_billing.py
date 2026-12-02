from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.reseller_trial_billing_accruing_item import ResellerTrialBillingAccruingItem


T = TypeVar("T", bound="ResellerTrialBilling")


@_attrs_define
class ResellerTrialBilling:
    """
    Attributes:
        billing_starts_at (datetime.datetime): When the trial ends. Client lines are billed only once a paid reseller
            plan is chosen, from the day it is chosen (which may be before this date); nothing from the trial is billed
            back.
        accruing (list[ResellerTrialBillingAccruingItem]): What the client lines come to at the prices that apply to the
            reseller today, per currency (one period of each live client subscription). During an unpaid trial that is LIST
            price (X93 B3); a paid reseller plan unlocks wholesale. Shown, never billed during the trial.
    """

    billing_starts_at: datetime.datetime
    accruing: list[ResellerTrialBillingAccruingItem]

    def to_dict(self) -> dict[str, Any]:
        billing_starts_at = self.billing_starts_at.isoformat()

        accruing = []
        for accruing_item_data in self.accruing:
            accruing_item = accruing_item_data.to_dict()
            accruing.append(accruing_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "billing_starts_at": billing_starts_at,
                "accruing": accruing,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_trial_billing_accruing_item import ResellerTrialBillingAccruingItem  # noqa: PLC0415

        d = dict(src_dict)
        billing_starts_at = datetime.datetime.fromisoformat(d.pop("billing_starts_at"))

        accruing = []
        _accruing = d.pop("accruing")
        for accruing_item_data in _accruing:
            accruing_item = ResellerTrialBillingAccruingItem.from_dict(accruing_item_data)

            accruing.append(accruing_item)

        reseller_trial_billing = cls(
            billing_starts_at=billing_starts_at,
            accruing=accruing,
        )

        return reseller_trial_billing
