from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_mrr_by_currency import AdminMrrByCurrency
    from ..models.admin_overview_fleet_hosts_item import AdminOverviewFleetHostsItem
    from ..models.admin_overview_fleet_summary import AdminOverviewFleetSummary
    from ..models.fleet_worker import FleetWorker
    from ..models.pipeline_health import PipelineHealth
    from ..models.provisioning_task import ProvisioningTask


T = TypeVar("T", bound="AdminOverview")


@_attrs_define
class AdminOverview:
    """⚖️ Owner, 2026-10-06 (*"Monthly recurring revenue on the homepage of the admin is full of test data too"*):
    `customers`, `active_sites` and MRR count STRANGERS only — our own internal, staff and test orgs are left out and
    counted in `excluded_internal` — and MRR is real active PAID subscriptions: not a closed org's, not comped, not
    inside a free window.

        Attributes:
            customers (int): TOTAL real customer accounts (not closed). The split is below.
            customers_paying (int): Active AND in good standing (owner 2026-11-25, DAY-0024): an active priced subscription
                that is not comped and not in a free window, or a hosting service charge, on an active org with nothing past
                due. Never a trial, never overdue.
            customers_trial (int): Not paying and not overdue, holding a live trial or a trialing subscription.
            customers_overdue (int): Suspended accounts, or accounts with a past-due subscription. Never counted as paying.
            active_sites (int):
            mrr_minor (int): Monthly recurring revenue in `currency` — the **USD slice only** (annual plans /12). ⛔ This is
                not the platform's MRR and never was: every subscription in another currency is excluded from it. A client that
                renders this alone under-reports revenue silently — on 2026-09-03 it showed $6.00 while EUR 169.99 was also
                active. Read `mrr_by_currency`.
            currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
            mrr_by_currency (list[AdminMrrByCurrency]): Monthly recurring revenue per currency, largest first, ties broken
                by code so the order is stable. Deliberately NOT converted to one figure: collapsing currencies needs a stated
                rate on a stated date, and a headline KPI is the wrong place to invent one.
            workers_healthy (int):
            workers_total (int):
            open_tickets (int): Tickets awaiting action across all tenants — `open` plus `pending`. `solved` is excluded: it
                is waiting on nothing from us.
            provisioning_now (int):
            fleet (list[FleetWorker]):
            fleet_summary (AdminOverviewFleetSummary): The same disjoint status counts `/v1/admin/fleet/servers` returns as
                `summary` (DAY-0024), so the Overview and the Fleet page can never disagree about a box.
            fleet_hosts (list[AdminOverviewFleetHostsItem]): The first hosts by name, each with the status the Fleet page
                shows.
            recent_provisioning (list[ProvisioningTask]):
            excluded_internal (int | Unset): Our own internal/staff/test orgs left out of every figure on this screen.
            pipeline (PipelineHealth | Unset):
    """

    customers: int
    customers_paying: int
    customers_trial: int
    customers_overdue: int
    active_sites: int
    mrr_minor: int
    currency: str
    mrr_by_currency: list[AdminMrrByCurrency]
    workers_healthy: int
    workers_total: int
    open_tickets: int
    provisioning_now: int
    fleet: list[FleetWorker]
    fleet_summary: AdminOverviewFleetSummary
    fleet_hosts: list[AdminOverviewFleetHostsItem]
    recent_provisioning: list[ProvisioningTask]
    excluded_internal: int | Unset = UNSET
    pipeline: PipelineHealth | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        customers = self.customers

        customers_paying = self.customers_paying

        customers_trial = self.customers_trial

        customers_overdue = self.customers_overdue

        active_sites = self.active_sites

        mrr_minor = self.mrr_minor

        currency = self.currency

        mrr_by_currency = []
        for mrr_by_currency_item_data in self.mrr_by_currency:
            mrr_by_currency_item = mrr_by_currency_item_data.to_dict()
            mrr_by_currency.append(mrr_by_currency_item)

        workers_healthy = self.workers_healthy

        workers_total = self.workers_total

        open_tickets = self.open_tickets

        provisioning_now = self.provisioning_now

        fleet = []
        for fleet_item_data in self.fleet:
            fleet_item = fleet_item_data.to_dict()
            fleet.append(fleet_item)

        fleet_summary = self.fleet_summary.to_dict()

        fleet_hosts = []
        for fleet_hosts_item_data in self.fleet_hosts:
            fleet_hosts_item = fleet_hosts_item_data.to_dict()
            fleet_hosts.append(fleet_hosts_item)

        recent_provisioning = []
        for recent_provisioning_item_data in self.recent_provisioning:
            recent_provisioning_item = recent_provisioning_item_data.to_dict()
            recent_provisioning.append(recent_provisioning_item)

        excluded_internal = self.excluded_internal

        pipeline: dict[str, Any] | Unset = UNSET
        if not isinstance(self.pipeline, Unset):
            pipeline = self.pipeline.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "customers": customers,
                "customers_paying": customers_paying,
                "customers_trial": customers_trial,
                "customers_overdue": customers_overdue,
                "active_sites": active_sites,
                "mrr_minor": mrr_minor,
                "currency": currency,
                "mrr_by_currency": mrr_by_currency,
                "workers_healthy": workers_healthy,
                "workers_total": workers_total,
                "open_tickets": open_tickets,
                "provisioning_now": provisioning_now,
                "fleet": fleet,
                "fleet_summary": fleet_summary,
                "fleet_hosts": fleet_hosts,
                "recent_provisioning": recent_provisioning,
            }
        )
        if excluded_internal is not UNSET:
            field_dict["excluded_internal"] = excluded_internal
        if pipeline is not UNSET:
            field_dict["pipeline"] = pipeline

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_mrr_by_currency import AdminMrrByCurrency  # noqa: PLC0415
        from ..models.admin_overview_fleet_hosts_item import AdminOverviewFleetHostsItem  # noqa: PLC0415
        from ..models.admin_overview_fleet_summary import AdminOverviewFleetSummary  # noqa: PLC0415
        from ..models.fleet_worker import FleetWorker  # noqa: PLC0415
        from ..models.pipeline_health import PipelineHealth  # noqa: PLC0415
        from ..models.provisioning_task import ProvisioningTask  # noqa: PLC0415

        d = dict(src_dict)
        customers = d.pop("customers")

        customers_paying = d.pop("customers_paying")

        customers_trial = d.pop("customers_trial")

        customers_overdue = d.pop("customers_overdue")

        active_sites = d.pop("active_sites")

        mrr_minor = d.pop("mrr_minor")

        currency = d.pop("currency")

        mrr_by_currency = []
        _mrr_by_currency = d.pop("mrr_by_currency")
        for mrr_by_currency_item_data in _mrr_by_currency:
            mrr_by_currency_item = AdminMrrByCurrency.from_dict(mrr_by_currency_item_data)

            mrr_by_currency.append(mrr_by_currency_item)

        workers_healthy = d.pop("workers_healthy")

        workers_total = d.pop("workers_total")

        open_tickets = d.pop("open_tickets")

        provisioning_now = d.pop("provisioning_now")

        fleet = []
        _fleet = d.pop("fleet")
        for fleet_item_data in _fleet:
            fleet_item = FleetWorker.from_dict(fleet_item_data)

            fleet.append(fleet_item)

        fleet_summary = AdminOverviewFleetSummary.from_dict(d.pop("fleet_summary"))

        fleet_hosts = []
        _fleet_hosts = d.pop("fleet_hosts")
        for fleet_hosts_item_data in _fleet_hosts:
            fleet_hosts_item = AdminOverviewFleetHostsItem.from_dict(fleet_hosts_item_data)

            fleet_hosts.append(fleet_hosts_item)

        recent_provisioning = []
        _recent_provisioning = d.pop("recent_provisioning")
        for recent_provisioning_item_data in _recent_provisioning:
            recent_provisioning_item = ProvisioningTask.from_dict(recent_provisioning_item_data)

            recent_provisioning.append(recent_provisioning_item)

        excluded_internal = d.pop("excluded_internal", UNSET)

        _pipeline = d.pop("pipeline", UNSET)
        pipeline: PipelineHealth | Unset
        if isinstance(_pipeline, Unset):
            pipeline = UNSET
        else:
            pipeline = PipelineHealth.from_dict(_pipeline)

        admin_overview = cls(
            customers=customers,
            customers_paying=customers_paying,
            customers_trial=customers_trial,
            customers_overdue=customers_overdue,
            active_sites=active_sites,
            mrr_minor=mrr_minor,
            currency=currency,
            mrr_by_currency=mrr_by_currency,
            workers_healthy=workers_healthy,
            workers_total=workers_total,
            open_tickets=open_tickets,
            provisioning_now=provisioning_now,
            fleet=fleet,
            fleet_summary=fleet_summary,
            fleet_hosts=fleet_hosts,
            recent_provisioning=recent_provisioning,
            excluded_internal=excluded_internal,
            pipeline=pipeline,
        )

        admin_overview.additional_properties = d
        return admin_overview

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
