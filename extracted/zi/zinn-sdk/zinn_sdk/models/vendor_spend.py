from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.vendor_spend_basis import VendorSpendBasis
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.vendor_account_machines import VendorAccountMachines


T = TypeVar("T", bound="VendorSpend")


@_attrs_define
class VendorSpend:
    """One platform vendor account's month-to-date spend and budget.

    Attributes:
        account_id (UUID):
        account (str): The account's label.
        vendor (str):  Example: hetzner.
        enabled (bool): Whether the account takes new placements.
        ok (bool): Whether the last read produced a figure. `false` means the alarm is blind for this account — never
            zero spend.
        amount_minor (int | None): Month-to-date spend in integer minor units of `currency`; `null` when it could not be
            read.
        currency (str): ISO 4217 currency the vendor states; empty when unread.
        basis (VendorSpendBasis): `vendor` = the vendor's own total; `estimate` = our arithmetic over its inventory (can
            only under-state).
        budget_minor (int | None):
        budget_currency (str):
        comparable (bool): Whether spend and budget exist in the same currency, so the alarm can compare them.
        detail (str):
        checked_at (datetime.datetime):
        machines (VendorAccountMachines | Unset): Growth or runaway. On an account customer servers are placed on, every
            machine the vendor runs is matched to our server row and to a paying owner (good standing). `classified: false`
            means the machines were NOT matched (our own fleet account, or the listing failed; `detail` says which) and is
            never "no runaway". Read-only: nothing is destroyed automatically. Empty object when the reading predates this
            field.
    """

    account_id: UUID
    account: str
    vendor: str
    enabled: bool
    ok: bool
    amount_minor: int | None
    currency: str
    basis: VendorSpendBasis
    budget_minor: int | None
    budget_currency: str
    comparable: bool
    detail: str
    checked_at: datetime.datetime
    machines: VendorAccountMachines | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        account_id = str(self.account_id)

        account = self.account

        vendor = self.vendor

        enabled = self.enabled

        ok = self.ok

        amount_minor: int | None
        amount_minor = self.amount_minor

        currency = self.currency

        basis = self.basis.value

        budget_minor: int | None
        budget_minor = self.budget_minor

        budget_currency = self.budget_currency

        comparable = self.comparable

        detail = self.detail

        checked_at = self.checked_at.isoformat()

        machines: dict[str, Any] | Unset = UNSET
        if not isinstance(self.machines, Unset):
            machines = self.machines.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "account_id": account_id,
                "account": account,
                "vendor": vendor,
                "enabled": enabled,
                "ok": ok,
                "amount_minor": amount_minor,
                "currency": currency,
                "basis": basis,
                "budget_minor": budget_minor,
                "budget_currency": budget_currency,
                "comparable": comparable,
                "detail": detail,
                "checked_at": checked_at,
            }
        )
        if machines is not UNSET:
            field_dict["machines"] = machines

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.vendor_account_machines import VendorAccountMachines  # noqa: PLC0415

        d = dict(src_dict)
        account_id = UUID(d.pop("account_id"))

        account = d.pop("account")

        vendor = d.pop("vendor")

        enabled = d.pop("enabled")

        ok = d.pop("ok")

        def _parse_amount_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor"))

        currency = d.pop("currency")

        basis = VendorSpendBasis(d.pop("basis"))

        def _parse_budget_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        budget_minor = _parse_budget_minor(d.pop("budget_minor"))

        budget_currency = d.pop("budget_currency")

        comparable = d.pop("comparable")

        detail = d.pop("detail")

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        _machines = d.pop("machines", UNSET)
        machines: VendorAccountMachines | Unset
        if isinstance(_machines, Unset):
            machines = UNSET
        else:
            machines = VendorAccountMachines.from_dict(_machines)

        vendor_spend = cls(
            account_id=account_id,
            account=account,
            vendor=vendor,
            enabled=enabled,
            ok=ok,
            amount_minor=amount_minor,
            currency=currency,
            basis=basis,
            budget_minor=budget_minor,
            budget_currency=budget_currency,
            comparable=comparable,
            detail=detail,
            checked_at=checked_at,
            machines=machines,
        )

        return vendor_spend
