from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarginLedgerRowsItem")


@_attrs_define
class MarginLedgerRowsItem:
    """
    Attributes:
        subject (str): The invoice line's description — what the customer was told they were buying. One row carries the
            fixed label `Credits not attributed to a plan`: a partial credit is a single synthetic line raised against a
            whole invoice, so it belongs to no catalogue row and is reported separately rather than spread across plans by a
            rule nobody chose.
        currency (str):
        revenue_minor (int): ⛔ Gross — before refunds.
        credit_minor (int): Refunded against this subject.
        net_revenue_minor (int):
        cost_minor (int | None | Unset): ⛔ `null` where nobody has entered a cost — never `0`. ⚖️ A refund does **not**
            reduce it: we still paid to serve the site, so a fully refunded month reports a loss of exactly the cost rather
            than netting to zero.
        margin_minor (int | None | Unset):
        margin_bps (int | None | Unset): Margin as basis points of **net** revenue. `null` on unknown cost **and** on
            zero net revenue: a percentage of nothing is not 0% and not 100%, it is undefined. ⛔ A fully refunded plan
            therefore reports `null` rather than a merely disappointing percentage of a sale that came back.
    """

    subject: str
    currency: str
    revenue_minor: int
    credit_minor: int
    net_revenue_minor: int
    cost_minor: int | None | Unset = UNSET
    margin_minor: int | None | Unset = UNSET
    margin_bps: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subject = self.subject

        currency = self.currency

        revenue_minor = self.revenue_minor

        credit_minor = self.credit_minor

        net_revenue_minor = self.net_revenue_minor

        cost_minor: int | None | Unset
        if isinstance(self.cost_minor, Unset):
            cost_minor = UNSET
        else:
            cost_minor = self.cost_minor

        margin_minor: int | None | Unset
        if isinstance(self.margin_minor, Unset):
            margin_minor = UNSET
        else:
            margin_minor = self.margin_minor

        margin_bps: int | None | Unset
        if isinstance(self.margin_bps, Unset):
            margin_bps = UNSET
        else:
            margin_bps = self.margin_bps

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subject": subject,
                "currency": currency,
                "revenue_minor": revenue_minor,
                "credit_minor": credit_minor,
                "net_revenue_minor": net_revenue_minor,
            }
        )
        if cost_minor is not UNSET:
            field_dict["cost_minor"] = cost_minor
        if margin_minor is not UNSET:
            field_dict["margin_minor"] = margin_minor
        if margin_bps is not UNSET:
            field_dict["margin_bps"] = margin_bps

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subject = d.pop("subject")

        currency = d.pop("currency")

        revenue_minor = d.pop("revenue_minor")

        credit_minor = d.pop("credit_minor")

        net_revenue_minor = d.pop("net_revenue_minor")

        def _parse_cost_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cost_minor = _parse_cost_minor(d.pop("cost_minor", UNSET))

        def _parse_margin_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        margin_minor = _parse_margin_minor(d.pop("margin_minor", UNSET))

        def _parse_margin_bps(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        margin_bps = _parse_margin_bps(d.pop("margin_bps", UNSET))

        margin_ledger_rows_item = cls(
            subject=subject,
            currency=currency,
            revenue_minor=revenue_minor,
            credit_minor=credit_minor,
            net_revenue_minor=net_revenue_minor,
            cost_minor=cost_minor,
            margin_minor=margin_minor,
            margin_bps=margin_bps,
        )

        margin_ledger_rows_item.additional_properties = d
        return margin_ledger_rows_item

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
