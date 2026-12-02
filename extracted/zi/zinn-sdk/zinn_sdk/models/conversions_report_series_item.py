from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ConversionsReportSeriesItem")


@_attrs_define
class ConversionsReportSeriesItem:
    """
    Attributes:
        signup (int):
        install (int):
        trial (int):
        purchase (int):
        renewal (int):
        refund (int):
        cancel (int):
        revenue_usd_minor (int): Net of tax
        refunded_usd_minor (int): Refunded
        period (datetime.date):
        key (str):
    """

    signup: int
    install: int
    trial: int
    purchase: int
    renewal: int
    refund: int
    cancel: int
    revenue_usd_minor: int
    refunded_usd_minor: int
    period: datetime.date
    key: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        signup = self.signup

        install = self.install

        trial = self.trial

        purchase = self.purchase

        renewal = self.renewal

        refund = self.refund

        cancel = self.cancel

        revenue_usd_minor = self.revenue_usd_minor

        refunded_usd_minor = self.refunded_usd_minor

        period = self.period.isoformat()

        key = self.key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "signup": signup,
                "install": install,
                "trial": trial,
                "purchase": purchase,
                "renewal": renewal,
                "refund": refund,
                "cancel": cancel,
                "revenue_usd_minor": revenue_usd_minor,
                "refunded_usd_minor": refunded_usd_minor,
                "period": period,
                "key": key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        signup = d.pop("signup")

        install = d.pop("install")

        trial = d.pop("trial")

        purchase = d.pop("purchase")

        renewal = d.pop("renewal")

        refund = d.pop("refund")

        cancel = d.pop("cancel")

        revenue_usd_minor = d.pop("revenue_usd_minor")

        refunded_usd_minor = d.pop("refunded_usd_minor")

        period = datetime.date.fromisoformat(d.pop("period"))

        key = d.pop("key")

        conversions_report_series_item = cls(
            signup=signup,
            install=install,
            trial=trial,
            purchase=purchase,
            renewal=renewal,
            refund=refund,
            cancel=cancel,
            revenue_usd_minor=revenue_usd_minor,
            refunded_usd_minor=refunded_usd_minor,
            period=period,
            key=key,
        )

        conversions_report_series_item.additional_properties = d
        return conversions_report_series_item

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
