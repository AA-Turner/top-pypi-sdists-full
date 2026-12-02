from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.vendor_balance_origin import VendorBalanceOrigin
from ..types import UNSET, Unset

T = TypeVar("T", bound="VendorBalance")


@_attrs_define
class VendorBalance:
    """One funding account's balance, as the engine last managed to read it. ⛔ No currency field: the vendor publishes
    none, and guessing one is forbidden.

        Attributes:
            origin (VendorBalanceOrigin): `pool` is a provider-account row, `connection` a credential connection. Both fund
                provisioning; the resolver tries them in that order. Example: pool.
            account (str): The account identifier. Example: 019fae66-bd19-7627-8e0d-935649e0caf3.
            category (str): The driver category it funds. Example: hosting_worker.
            vendor (str): The vendor key. Example: twentyi.
            raw (str): The vendor's own string, verbatim. Empty when the read failed. Render THIS, never a formatted amount
                with a currency symbol in front of it. Example: 0.00.
            amount (float | None): The same figure as a plain number, or `null` when it could not be read as one — which is
                a different fact from zero and must never render as one. Example: 0.
            ok (bool): Whether the last attempt produced a usable number. Example: True.
            detail (str): Why not, in the engine's words. Empty when `ok`.
            checked_at (datetime.datetime): When the figure was read. Example: 2026-08-05T16:20:00Z.
            currency (str | Unset): ISO 4217 code of the account's own currency when the vendor states it or the connection
                is configured with it; empty when unknown. The low-balance alarm line (USD 100 by default, converted into this
                currency) applies only when it is set. Example: GBP.
    """

    origin: VendorBalanceOrigin
    account: str
    category: str
    vendor: str
    raw: str
    amount: float | None
    ok: bool
    detail: str
    checked_at: datetime.datetime
    currency: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        origin = self.origin.value

        account = self.account

        category = self.category

        vendor = self.vendor

        raw = self.raw

        amount: float | None
        amount = self.amount

        ok = self.ok

        detail = self.detail

        checked_at = self.checked_at.isoformat()

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "origin": origin,
                "account": account,
                "category": category,
                "vendor": vendor,
                "raw": raw,
                "amount": amount,
                "ok": ok,
                "detail": detail,
                "checked_at": checked_at,
            }
        )
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        origin = VendorBalanceOrigin(d.pop("origin"))

        account = d.pop("account")

        category = d.pop("category")

        vendor = d.pop("vendor")

        raw = d.pop("raw")

        def _parse_amount(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        amount = _parse_amount(d.pop("amount"))

        ok = d.pop("ok")

        detail = d.pop("detail")

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        currency = d.pop("currency", UNSET)

        vendor_balance = cls(
            origin=origin,
            account=account,
            category=category,
            vendor=vendor,
            raw=raw,
            amount=amount,
            ok=ok,
            detail=detail,
            checked_at=checked_at,
            currency=currency,
        )

        return vendor_balance
