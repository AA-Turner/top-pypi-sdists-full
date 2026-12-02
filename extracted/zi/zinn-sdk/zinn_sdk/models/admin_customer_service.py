from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_customer_service_status import AdminCustomerServiceStatus

T = TypeVar("T", bound="AdminCustomerService")


@_attrs_define
class AdminCustomerService:
    """
    Attributes:
        plan_name (str):
        product_line (str):
        status (AdminCustomerServiceStatus):
        amount_minor (int):
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        interval (str):
        renews_at (datetime.datetime):
        auto_renew (bool):
        comped (bool): Granted free indefinitely by staff — never bills.
    """

    plan_name: str
    product_line: str
    status: AdminCustomerServiceStatus
    amount_minor: int
    currency: str
    interval: str
    renews_at: datetime.datetime
    auto_renew: bool
    comped: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_name = self.plan_name

        product_line = self.product_line

        status = self.status.value

        amount_minor = self.amount_minor

        currency = self.currency

        interval = self.interval

        renews_at = self.renews_at.isoformat()

        auto_renew = self.auto_renew

        comped = self.comped

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_name": plan_name,
                "product_line": product_line,
                "status": status,
                "amount_minor": amount_minor,
                "currency": currency,
                "interval": interval,
                "renews_at": renews_at,
                "auto_renew": auto_renew,
                "comped": comped,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_name = d.pop("plan_name")

        product_line = d.pop("product_line")

        status = AdminCustomerServiceStatus(d.pop("status"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        interval = d.pop("interval")

        renews_at = datetime.datetime.fromisoformat(d.pop("renews_at"))

        auto_renew = d.pop("auto_renew")

        comped = d.pop("comped")

        admin_customer_service = cls(
            plan_name=plan_name,
            product_line=product_line,
            status=status,
            amount_minor=amount_minor,
            currency=currency,
            interval=interval,
            renews_at=renews_at,
            auto_renew=auto_renew,
            comped=comped,
        )

        admin_customer_service.additional_properties = d
        return admin_customer_service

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
