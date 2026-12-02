from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_cdn_budget_state import SiteCdnBudgetState
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCdnBudget")


@_attrs_define
class SiteCdnBudget:
    """
    Attributes:
        cap_minor (int): This site's ceiling in integer minor units. `0` means no per-site ceiling — the account cap
            alone applies.
        spent_period_minor (int):
        state (SiteCdnBudgetState): Four states rather than a boolean, because the remedy differs: the customer's own
            cap is self-service, a standing lapse needs a payment, and a staff pause needs staff.
        metered (bool): Whether this site is on the tier that pays per gigabyte.
        paused_reason (str | Unset):
        serving (bool | Unset): Whether the **metered** CDN is serving right now. Reads both this site's state and its
            account's, because either can pause it.

            ⛔ **Absent entirely when `metered` is `false`**, rather than sent as `false`. A site on the free or included
            tier has no credit account by design, so a `false` here would tell a customer their working CDN is off because
            they are not paying for a product they never bought. Absence means not applicable.
        currency (str | Unset): ISO code denominating `cap_minor` and `spent_period_minor` (§2.8). ⛔ Absent when the org
            has not opened metered credit, because minor units without an exponent are unreadable: a zero-decimal currency
            seeded into an amount field on an assumed exponent of 2 comes back a hundredfold wrong on the next save.
    """

    cap_minor: int
    spent_period_minor: int
    state: SiteCdnBudgetState
    metered: bool
    paused_reason: str | Unset = UNSET
    serving: bool | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cap_minor = self.cap_minor

        spent_period_minor = self.spent_period_minor

        state = self.state.value

        metered = self.metered

        paused_reason = self.paused_reason

        serving = self.serving

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cap_minor": cap_minor,
                "spent_period_minor": spent_period_minor,
                "state": state,
                "metered": metered,
            }
        )
        if paused_reason is not UNSET:
            field_dict["paused_reason"] = paused_reason
        if serving is not UNSET:
            field_dict["serving"] = serving
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cap_minor = d.pop("cap_minor")

        spent_period_minor = d.pop("spent_period_minor")

        state = SiteCdnBudgetState(d.pop("state"))

        metered = d.pop("metered")

        paused_reason = d.pop("paused_reason", UNSET)

        serving = d.pop("serving", UNSET)

        currency = d.pop("currency", UNSET)

        site_cdn_budget = cls(
            cap_minor=cap_minor,
            spent_period_minor=spent_period_minor,
            state=state,
            metered=metered,
            paused_reason=paused_reason,
            serving=serving,
            currency=currency,
        )

        site_cdn_budget.additional_properties = d
        return site_cdn_budget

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
