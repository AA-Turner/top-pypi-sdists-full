from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.business_billing_method import BusinessBillingMethod
    from ..models.business_churn import BusinessChurn
    from ..models.business_line_metrics import BusinessLineMetrics
    from ..models.business_manual_renewal import BusinessManualRenewal
    from ..models.business_marketplace import BusinessMarketplace


T = TypeVar("T", bound="BusinessMetrics")


@_attrs_define
class BusinessMetrics:
    """
    Attributes:
        since (datetime.date):
        until (datetime.date):
        currency (str):
        total (BusinessLineMetrics):
        lines (list[BusinessLineMetrics]):
        mrr_by_month (list[list[Any]]): `[month, mrr_minor]` pairs, oldest first — the growth series.
        revenue_by_source (list[list[Any]]): `[source, orders, revenue_minor]` — the acquisition channel from the org's
            attribution. An org with no attribution is reported as `direct`, never dropped.
        churn (BusinessChurn): Org-level, windowed churn, net of moves. **An organisation that held a live paying
            subscription at the START of the window and holds none at the END of it.** A plan change, a product-line move, a
            currency change and a payment-method switch all leave the org in both sets, so none of them is a loss.
            ⛔ The counts ship BESIDE the rate deliberately. A rate alone is not reportable: production rendered `71.4%` from
            five cancelled subscription ROWS and two live ones on a platform that has never taken a payment, and anybody who
            could see the two numbers next to the percentage would have known instantly that it meant nothing.
        billing_methods (list[BusinessBillingMethod]):
        manual_renewal (list[BusinessManualRenewal]):
        marketplace (BusinessMarketplace): The marketplace's own numbers. ⛔ `gross_minor` is what BUYERS paid and is
            **not** platform revenue; `commission_minor` is. The platform is merchant of record on every marketplace sale
            but keeps the commission, so adding gross to hosting MRR would overstate platform revenue by roughly the inverse
            of the take rate.
    """

    since: datetime.date
    until: datetime.date
    currency: str
    total: BusinessLineMetrics
    lines: list[BusinessLineMetrics]
    mrr_by_month: list[list[Any]]
    revenue_by_source: list[list[Any]]
    churn: BusinessChurn
    billing_methods: list[BusinessBillingMethod]
    manual_renewal: list[BusinessManualRenewal]
    marketplace: BusinessMarketplace
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        since = self.since.isoformat()

        until = self.until.isoformat()

        currency = self.currency

        total = self.total.to_dict()

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        mrr_by_month = []
        for mrr_by_month_item_data in self.mrr_by_month:
            mrr_by_month_item = mrr_by_month_item_data

            mrr_by_month.append(mrr_by_month_item)

        revenue_by_source = []
        for revenue_by_source_item_data in self.revenue_by_source:
            revenue_by_source_item = revenue_by_source_item_data

            revenue_by_source.append(revenue_by_source_item)

        churn = self.churn.to_dict()

        billing_methods = []
        for billing_methods_item_data in self.billing_methods:
            billing_methods_item = billing_methods_item_data.to_dict()
            billing_methods.append(billing_methods_item)

        manual_renewal = []
        for manual_renewal_item_data in self.manual_renewal:
            manual_renewal_item = manual_renewal_item_data.to_dict()
            manual_renewal.append(manual_renewal_item)

        marketplace = self.marketplace.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "since": since,
                "until": until,
                "currency": currency,
                "total": total,
                "lines": lines,
                "mrr_by_month": mrr_by_month,
                "revenue_by_source": revenue_by_source,
                "churn": churn,
                "billing_methods": billing_methods,
                "manual_renewal": manual_renewal,
                "marketplace": marketplace,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.business_billing_method import BusinessBillingMethod  # noqa: PLC0415
        from ..models.business_churn import BusinessChurn  # noqa: PLC0415
        from ..models.business_line_metrics import BusinessLineMetrics  # noqa: PLC0415
        from ..models.business_manual_renewal import BusinessManualRenewal  # noqa: PLC0415
        from ..models.business_marketplace import BusinessMarketplace  # noqa: PLC0415

        d = dict(src_dict)
        since = datetime.date.fromisoformat(d.pop("since"))

        until = datetime.date.fromisoformat(d.pop("until"))

        currency = d.pop("currency")

        total = BusinessLineMetrics.from_dict(d.pop("total"))

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = BusinessLineMetrics.from_dict(lines_item_data)

            lines.append(lines_item)

        mrr_by_month = []
        _mrr_by_month = d.pop("mrr_by_month")
        for mrr_by_month_item_data in _mrr_by_month:
            mrr_by_month_item = cast(list[Any], mrr_by_month_item_data)

            mrr_by_month.append(mrr_by_month_item)

        revenue_by_source = []
        _revenue_by_source = d.pop("revenue_by_source")
        for revenue_by_source_item_data in _revenue_by_source:
            revenue_by_source_item = cast(list[Any], revenue_by_source_item_data)

            revenue_by_source.append(revenue_by_source_item)

        churn = BusinessChurn.from_dict(d.pop("churn"))

        billing_methods = []
        _billing_methods = d.pop("billing_methods")
        for billing_methods_item_data in _billing_methods:
            billing_methods_item = BusinessBillingMethod.from_dict(billing_methods_item_data)

            billing_methods.append(billing_methods_item)

        manual_renewal = []
        _manual_renewal = d.pop("manual_renewal")
        for manual_renewal_item_data in _manual_renewal:
            manual_renewal_item = BusinessManualRenewal.from_dict(manual_renewal_item_data)

            manual_renewal.append(manual_renewal_item)

        marketplace = BusinessMarketplace.from_dict(d.pop("marketplace"))

        business_metrics = cls(
            since=since,
            until=until,
            currency=currency,
            total=total,
            lines=lines,
            mrr_by_month=mrr_by_month,
            revenue_by_source=revenue_by_source,
            churn=churn,
            billing_methods=billing_methods,
            manual_renewal=manual_renewal,
            marketplace=marketplace,
        )

        business_metrics.additional_properties = d
        return business_metrics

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
