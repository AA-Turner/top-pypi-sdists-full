from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminMrrBreakdownCustomersResultsItem")


@_attrs_define
class AdminMrrBreakdownCustomersResultsItem:
    """
    Attributes:
        org_id (UUID):
        org_name (str):
        item (str):
        amount_minor (int | None): The price per interval (net).
        currency (str):
        interval (str):
        monthly_minor (int | None):
        usd_minor (int | None):
        method (str): Mandate gateway (stripe, paypal, …), manual, or trial.
        until (None | str): Paid-through / next charge / expiry / trial end.
    """

    org_id: UUID
    org_name: str
    item: str
    amount_minor: int | None
    currency: str
    interval: str
    monthly_minor: int | None
    usd_minor: int | None
    method: str
    until: None | str

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        org_name = self.org_name

        item = self.item

        amount_minor: int | None
        amount_minor = self.amount_minor

        currency = self.currency

        interval = self.interval

        monthly_minor: int | None
        monthly_minor = self.monthly_minor

        usd_minor: int | None
        usd_minor = self.usd_minor

        method = self.method

        until: None | str
        until = self.until

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "org_id": org_id,
                "org_name": org_name,
                "item": item,
                "amount_minor": amount_minor,
                "currency": currency,
                "interval": interval,
                "monthly_minor": monthly_minor,
                "usd_minor": usd_minor,
                "method": method,
                "until": until,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        item = d.pop("item")

        def _parse_amount_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor"))

        currency = d.pop("currency")

        interval = d.pop("interval")

        def _parse_monthly_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_minor = _parse_monthly_minor(d.pop("monthly_minor"))

        def _parse_usd_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        usd_minor = _parse_usd_minor(d.pop("usd_minor"))

        method = d.pop("method")

        def _parse_until(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        until = _parse_until(d.pop("until"))

        admin_mrr_breakdown_customers_results_item = cls(
            org_id=org_id,
            org_name=org_name,
            item=item,
            amount_minor=amount_minor,
            currency=currency,
            interval=interval,
            monthly_minor=monthly_minor,
            usd_minor=usd_minor,
            method=method,
            until=until,
        )

        return admin_mrr_breakdown_customers_results_item
