from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AiSiteAgentAllowance")


@_attrs_define
class AiSiteAgentAllowance:
    """
    Attributes:
        tier (str): The tier this organization falls into.
        monthly (int): Checks from the tier, per month.
        granted (int): Extra checks granted by staff that have not expired.
        total (int): `monthly` + `granted`.
        used (int): Billable checks used this period. Ticket and staff checks are never counted.
        remaining (int):
        exhausted (bool): The monthly allowance is spent. ⛔ This does NOT mean checks are refused — see `credit_checks`.
            Rendering "0 left" on this field alone tells a customer whose credit covers hundreds more that they must stop.
        in_good_standing (bool): False while the account is suspended or unpaid. Pauses metered checks only — the ticket
            path stays free and previously-purchased results stay readable.
        period_start (datetime.datetime):
        credit_checks (int | Unset): How many further checks the organization's Zinn® AI credit would cover once the
            allowance is gone. The allowance is the *included* tier of the one meter; beyond it a check is funded from
            credit and debited per run.
        exhausted_entirely (bool | Unset): Out of allowance AND out of credit — the only state in which a self-serve
            check is actually refused.
    """

    tier: str
    monthly: int
    granted: int
    total: int
    used: int
    remaining: int
    exhausted: bool
    in_good_standing: bool
    period_start: datetime.datetime
    credit_checks: int | Unset = UNSET
    exhausted_entirely: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        tier = self.tier

        monthly = self.monthly

        granted = self.granted

        total = self.total

        used = self.used

        remaining = self.remaining

        exhausted = self.exhausted

        in_good_standing = self.in_good_standing

        period_start = self.period_start.isoformat()

        credit_checks = self.credit_checks

        exhausted_entirely = self.exhausted_entirely

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "tier": tier,
                "monthly": monthly,
                "granted": granted,
                "total": total,
                "used": used,
                "remaining": remaining,
                "exhausted": exhausted,
                "in_good_standing": in_good_standing,
                "period_start": period_start,
            }
        )
        if credit_checks is not UNSET:
            field_dict["credit_checks"] = credit_checks
        if exhausted_entirely is not UNSET:
            field_dict["exhausted_entirely"] = exhausted_entirely

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tier = d.pop("tier")

        monthly = d.pop("monthly")

        granted = d.pop("granted")

        total = d.pop("total")

        used = d.pop("used")

        remaining = d.pop("remaining")

        exhausted = d.pop("exhausted")

        in_good_standing = d.pop("in_good_standing")

        period_start = datetime.datetime.fromisoformat(d.pop("period_start"))

        credit_checks = d.pop("credit_checks", UNSET)

        exhausted_entirely = d.pop("exhausted_entirely", UNSET)

        ai_site_agent_allowance = cls(
            tier=tier,
            monthly=monthly,
            granted=granted,
            total=total,
            used=used,
            remaining=remaining,
            exhausted=exhausted,
            in_good_standing=in_good_standing,
            period_start=period_start,
            credit_checks=credit_checks,
            exhausted_entirely=exhausted_entirely,
        )

        ai_site_agent_allowance.additional_properties = d
        return ai_site_agent_allowance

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
