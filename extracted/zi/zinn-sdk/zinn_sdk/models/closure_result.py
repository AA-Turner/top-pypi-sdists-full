from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ClosureResult")


@_attrs_define
class ClosureResult:
    """What one closure run actually did.

    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        sites_torn_down (list[UUID]):
        orgs_reparented (list[UUID]):
        domains_retained (list[UUID]):
        renewals_stopped (list[UUID]): The organization's own subscriptions whose renewal the closure switched off (a
            PayPal agreement is also cancelled at PayPal). A closed organization is never charged again: the period already
            paid for runs out and the subscription expires. Nothing is refunded or prorated. Client organizations are re-
            parented and keep renewing.
        trials_canceled (list[UUID]): The organization's own trials that were still active and were cancelled with it. A
            cancelled trial is final and its product line stays used, so closing an account never earns a second trial.
            Converted, expired and switched trials are left as they were.
        orders_canceled (list[UUID]): The organization's own unpaid orders (draft, awaiting payment or payment failed)
            cancelled with it, so a closed account has no order left to pay. An order paid while the closure ran is left
            paid. Orders are not debts: an unpaid invoice stops the closure before this step (409).
        carts_abandoned (list[UUID]): The organization's own open baskets marked abandoned with it, so a closed account
            is never sent a basket reminder.
        dns_zones_deleted (list[UUID]): The organization's DNS zone records (our mirror of each zone, with its records)
            deleted with it. A zone the platform created for a site being torn down is kept until that site's teardown has
            removed the zone itself, then deleted too. DNS zones at the customer's own provider are not touched.
        failures (list[list[str]]): `[id, error_class]` pairs for sites whose teardown could not be armed and
            subscriptions whose renewal could not be stopped. ⛔ **Non-empty means the org is still OPEN** and the closure
            should be retried — it is never silently counted as done, because a closure reported complete over a live
            managed hosting package is a bill nobody looks at again.
    """

    org_id: UUID
    sites_torn_down: list[UUID]
    orgs_reparented: list[UUID]
    domains_retained: list[UUID]
    renewals_stopped: list[UUID]
    trials_canceled: list[UUID]
    orders_canceled: list[UUID]
    carts_abandoned: list[UUID]
    dns_zones_deleted: list[UUID]
    failures: list[list[str]]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        sites_torn_down = []
        for sites_torn_down_item_data in self.sites_torn_down:
            sites_torn_down_item = str(sites_torn_down_item_data)
            sites_torn_down.append(sites_torn_down_item)

        orgs_reparented = []
        for orgs_reparented_item_data in self.orgs_reparented:
            orgs_reparented_item = str(orgs_reparented_item_data)
            orgs_reparented.append(orgs_reparented_item)

        domains_retained = []
        for domains_retained_item_data in self.domains_retained:
            domains_retained_item = str(domains_retained_item_data)
            domains_retained.append(domains_retained_item)

        renewals_stopped = []
        for renewals_stopped_item_data in self.renewals_stopped:
            renewals_stopped_item = str(renewals_stopped_item_data)
            renewals_stopped.append(renewals_stopped_item)

        trials_canceled = []
        for trials_canceled_item_data in self.trials_canceled:
            trials_canceled_item = str(trials_canceled_item_data)
            trials_canceled.append(trials_canceled_item)

        orders_canceled = []
        for orders_canceled_item_data in self.orders_canceled:
            orders_canceled_item = str(orders_canceled_item_data)
            orders_canceled.append(orders_canceled_item)

        carts_abandoned = []
        for carts_abandoned_item_data in self.carts_abandoned:
            carts_abandoned_item = str(carts_abandoned_item_data)
            carts_abandoned.append(carts_abandoned_item)

        dns_zones_deleted = []
        for dns_zones_deleted_item_data in self.dns_zones_deleted:
            dns_zones_deleted_item = str(dns_zones_deleted_item_data)
            dns_zones_deleted.append(dns_zones_deleted_item)

        failures = []
        for failures_item_data in self.failures:
            failures_item = failures_item_data

            failures.append(failures_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "sites_torn_down": sites_torn_down,
                "orgs_reparented": orgs_reparented,
                "domains_retained": domains_retained,
                "renewals_stopped": renewals_stopped,
                "trials_canceled": trials_canceled,
                "orders_canceled": orders_canceled,
                "carts_abandoned": carts_abandoned,
                "dns_zones_deleted": dns_zones_deleted,
                "failures": failures,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        sites_torn_down = []
        _sites_torn_down = d.pop("sites_torn_down")
        for sites_torn_down_item_data in _sites_torn_down:
            sites_torn_down_item = UUID(sites_torn_down_item_data)

            sites_torn_down.append(sites_torn_down_item)

        orgs_reparented = []
        _orgs_reparented = d.pop("orgs_reparented")
        for orgs_reparented_item_data in _orgs_reparented:
            orgs_reparented_item = UUID(orgs_reparented_item_data)

            orgs_reparented.append(orgs_reparented_item)

        domains_retained = []
        _domains_retained = d.pop("domains_retained")
        for domains_retained_item_data in _domains_retained:
            domains_retained_item = UUID(domains_retained_item_data)

            domains_retained.append(domains_retained_item)

        renewals_stopped = []
        _renewals_stopped = d.pop("renewals_stopped")
        for renewals_stopped_item_data in _renewals_stopped:
            renewals_stopped_item = UUID(renewals_stopped_item_data)

            renewals_stopped.append(renewals_stopped_item)

        trials_canceled = []
        _trials_canceled = d.pop("trials_canceled")
        for trials_canceled_item_data in _trials_canceled:
            trials_canceled_item = UUID(trials_canceled_item_data)

            trials_canceled.append(trials_canceled_item)

        orders_canceled = []
        _orders_canceled = d.pop("orders_canceled")
        for orders_canceled_item_data in _orders_canceled:
            orders_canceled_item = UUID(orders_canceled_item_data)

            orders_canceled.append(orders_canceled_item)

        carts_abandoned = []
        _carts_abandoned = d.pop("carts_abandoned")
        for carts_abandoned_item_data in _carts_abandoned:
            carts_abandoned_item = UUID(carts_abandoned_item_data)

            carts_abandoned.append(carts_abandoned_item)

        dns_zones_deleted = []
        _dns_zones_deleted = d.pop("dns_zones_deleted")
        for dns_zones_deleted_item_data in _dns_zones_deleted:
            dns_zones_deleted_item = UUID(dns_zones_deleted_item_data)

            dns_zones_deleted.append(dns_zones_deleted_item)

        failures = []
        _failures = d.pop("failures")
        for failures_item_data in _failures:
            failures_item = cast(list[str], failures_item_data)

            failures.append(failures_item)

        closure_result = cls(
            org_id=org_id,
            sites_torn_down=sites_torn_down,
            orgs_reparented=orgs_reparented,
            domains_retained=domains_retained,
            renewals_stopped=renewals_stopped,
            trials_canceled=trials_canceled,
            orders_canceled=orders_canceled,
            carts_abandoned=carts_abandoned,
            dns_zones_deleted=dns_zones_deleted,
            failures=failures,
        )

        closure_result.additional_properties = d
        return closure_result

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
