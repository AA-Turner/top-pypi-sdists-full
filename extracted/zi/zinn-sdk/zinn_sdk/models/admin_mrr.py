from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_mrr_by_currency_item import AdminMrrByCurrencyItem
    from ..models.admin_mrr_by_plan_item import AdminMrrByPlanItem
    from ..models.admin_mrr_manual_pay import AdminMrrManualPay
    from ..models.admin_mrr_overdue import AdminMrrOverdue
    from ..models.admin_mrr_scheduled_unbilled import AdminMrrScheduledUnbilled


T = TypeVar("T", bound="AdminMrr")


@_attrs_define
class AdminMrr:
    """
    Attributes:
        as_of (datetime.datetime):
        usd_minor (int | None): Net MRR in US cents.
        gbp_minor (int | None): Net MRR in pence (USD total at the stored GBP rate).
        fx_fetched_at (datetime.datetime | None): Oldest fetch time among the stored rates used.
        missing_rates (list[str]):
        paying_orgs (int):
        subscriptions (int):
        recurring_charges (int):
        overdue (AdminMrrOverdue):
        scheduled_unbilled (AdminMrrScheduledUnbilled): Contracted recurring charges counted in the figure that were
            never billed yet (standard MRR, DAY-0024). Already inside usd_minor; shown so it is not read as money received.
        manual_pay (AdminMrrManualPay): Counted subscriptions and recurring charges on an organisation with no auto-
            renew mandate (they renew only when the customer pays by hand). Already inside usd_minor.
        by_currency (list[AdminMrrByCurrencyItem]):
        by_plan (list[AdminMrrByPlanItem]):
        domain_renewals (int | Unset): Registered, auto-renewing, paid-up domains whose renewal is recurring revenue
            (DAY-0882). NOT inside usd_minor: domains are their own section (owner 2026-11-26).
        unpriced_domain_renewals (int | Unset): Domains left out because their renewal could not be priced (never
            counted as free).
        domain_usd_minor (int | None | Unset): The domains' own MRR in US cents (renewal net price / 12 per year of
            term). NOT inside usd_minor.
        domain_gbp_minor (int | None | Unset): The domains' own MRR in pence.
    """

    as_of: datetime.datetime
    usd_minor: int | None
    gbp_minor: int | None
    fx_fetched_at: datetime.datetime | None
    missing_rates: list[str]
    paying_orgs: int
    subscriptions: int
    recurring_charges: int
    overdue: AdminMrrOverdue
    scheduled_unbilled: AdminMrrScheduledUnbilled
    manual_pay: AdminMrrManualPay
    by_currency: list[AdminMrrByCurrencyItem]
    by_plan: list[AdminMrrByPlanItem]
    domain_renewals: int | Unset = UNSET
    unpriced_domain_renewals: int | Unset = UNSET
    domain_usd_minor: int | None | Unset = UNSET
    domain_gbp_minor: int | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        as_of = self.as_of.isoformat()

        usd_minor: int | None
        usd_minor = self.usd_minor

        gbp_minor: int | None
        gbp_minor = self.gbp_minor

        fx_fetched_at: None | str
        if isinstance(self.fx_fetched_at, datetime.datetime):
            fx_fetched_at = self.fx_fetched_at.isoformat()
        else:
            fx_fetched_at = self.fx_fetched_at

        missing_rates = self.missing_rates

        paying_orgs = self.paying_orgs

        subscriptions = self.subscriptions

        recurring_charges = self.recurring_charges

        overdue = self.overdue.to_dict()

        scheduled_unbilled = self.scheduled_unbilled.to_dict()

        manual_pay = self.manual_pay.to_dict()

        by_currency = []
        for by_currency_item_data in self.by_currency:
            by_currency_item = by_currency_item_data.to_dict()
            by_currency.append(by_currency_item)

        by_plan = []
        for by_plan_item_data in self.by_plan:
            by_plan_item = by_plan_item_data.to_dict()
            by_plan.append(by_plan_item)

        domain_renewals = self.domain_renewals

        unpriced_domain_renewals = self.unpriced_domain_renewals

        domain_usd_minor: int | None | Unset
        if isinstance(self.domain_usd_minor, Unset):
            domain_usd_minor = UNSET
        else:
            domain_usd_minor = self.domain_usd_minor

        domain_gbp_minor: int | None | Unset
        if isinstance(self.domain_gbp_minor, Unset):
            domain_gbp_minor = UNSET
        else:
            domain_gbp_minor = self.domain_gbp_minor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "as_of": as_of,
                "usd_minor": usd_minor,
                "gbp_minor": gbp_minor,
                "fx_fetched_at": fx_fetched_at,
                "missing_rates": missing_rates,
                "paying_orgs": paying_orgs,
                "subscriptions": subscriptions,
                "recurring_charges": recurring_charges,
                "overdue": overdue,
                "scheduled_unbilled": scheduled_unbilled,
                "manual_pay": manual_pay,
                "by_currency": by_currency,
                "by_plan": by_plan,
            }
        )
        if domain_renewals is not UNSET:
            field_dict["domain_renewals"] = domain_renewals
        if unpriced_domain_renewals is not UNSET:
            field_dict["unpriced_domain_renewals"] = unpriced_domain_renewals
        if domain_usd_minor is not UNSET:
            field_dict["domain_usd_minor"] = domain_usd_minor
        if domain_gbp_minor is not UNSET:
            field_dict["domain_gbp_minor"] = domain_gbp_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_mrr_by_currency_item import AdminMrrByCurrencyItem  # noqa: PLC0415
        from ..models.admin_mrr_by_plan_item import AdminMrrByPlanItem  # noqa: PLC0415
        from ..models.admin_mrr_manual_pay import AdminMrrManualPay  # noqa: PLC0415
        from ..models.admin_mrr_overdue import AdminMrrOverdue  # noqa: PLC0415
        from ..models.admin_mrr_scheduled_unbilled import AdminMrrScheduledUnbilled  # noqa: PLC0415

        d = dict(src_dict)
        as_of = datetime.datetime.fromisoformat(d.pop("as_of"))

        def _parse_usd_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        usd_minor = _parse_usd_minor(d.pop("usd_minor"))

        def _parse_gbp_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        gbp_minor = _parse_gbp_minor(d.pop("gbp_minor"))

        def _parse_fx_fetched_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                fx_fetched_at_type_0 = datetime.datetime.fromisoformat(data)

                return fx_fetched_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        fx_fetched_at = _parse_fx_fetched_at(d.pop("fx_fetched_at"))

        missing_rates = cast(list[str], d.pop("missing_rates"))

        paying_orgs = d.pop("paying_orgs")

        subscriptions = d.pop("subscriptions")

        recurring_charges = d.pop("recurring_charges")

        overdue = AdminMrrOverdue.from_dict(d.pop("overdue"))

        scheduled_unbilled = AdminMrrScheduledUnbilled.from_dict(d.pop("scheduled_unbilled"))

        manual_pay = AdminMrrManualPay.from_dict(d.pop("manual_pay"))

        by_currency = []
        _by_currency = d.pop("by_currency")
        for by_currency_item_data in _by_currency:
            by_currency_item = AdminMrrByCurrencyItem.from_dict(by_currency_item_data)

            by_currency.append(by_currency_item)

        by_plan = []
        _by_plan = d.pop("by_plan")
        for by_plan_item_data in _by_plan:
            by_plan_item = AdminMrrByPlanItem.from_dict(by_plan_item_data)

            by_plan.append(by_plan_item)

        domain_renewals = d.pop("domain_renewals", UNSET)

        unpriced_domain_renewals = d.pop("unpriced_domain_renewals", UNSET)

        def _parse_domain_usd_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        domain_usd_minor = _parse_domain_usd_minor(d.pop("domain_usd_minor", UNSET))

        def _parse_domain_gbp_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        domain_gbp_minor = _parse_domain_gbp_minor(d.pop("domain_gbp_minor", UNSET))

        admin_mrr = cls(
            as_of=as_of,
            usd_minor=usd_minor,
            gbp_minor=gbp_minor,
            fx_fetched_at=fx_fetched_at,
            missing_rates=missing_rates,
            paying_orgs=paying_orgs,
            subscriptions=subscriptions,
            recurring_charges=recurring_charges,
            overdue=overdue,
            scheduled_unbilled=scheduled_unbilled,
            manual_pay=manual_pay,
            by_currency=by_currency,
            by_plan=by_plan,
            domain_renewals=domain_renewals,
            unpriced_domain_renewals=unpriced_domain_renewals,
            domain_usd_minor=domain_usd_minor,
            domain_gbp_minor=domain_gbp_minor,
        )

        return admin_mrr
