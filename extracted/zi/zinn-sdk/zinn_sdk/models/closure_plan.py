from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ClosurePlan")


@_attrs_define
class ClosurePlan:
    """What closing an organization would do, computed **before** anything is done and by the same function the closure
    runs.

        Attributes:
            org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            org_type (str):
            site_ids (list[UUID]): Sites that will be torn down, through the ordinary teardown — so they land in
                `DeletedSite` and stay restorable for the whole retention window.
            reparented_org_ids (list[UUID]): D-W15-11 — client orgs re-parented to Zinn®. Never torn down.
            retained_domain_ids (list[UUID]): D-W15-12 — domains that keep renewing and stay the customer's. Reported so
                nobody discovers on an invoice what closing did not stop paying for.
            app_ids (list[UUID]): Zinn® Deploy apps. They stop at once and are deleted with all their data 30 days after
                closing; an account reopened before then keeps them.
            forfeited_credit_minor (int): ⚖️ Wallet credit this organization holds and will **LOSE** on closure — *"credit
                is not returnable ever, even on account closure etc."*.

                ⛔ Reported for the same reason `retained_domain_ids` is: the consequence must be visible **before** the button,
                not discovered after it. ⛔⛔ And unlike `outstanding_minor` it does **not** block: that is money owed to us and
                refusing is right, this is money already paid to us. Refusing on it would trap a customer who wants to leave
                over a balance they cannot spend down; omitting it would take their money without telling them.

                Zero for almost every organization. Non-zero is exactly the case that needs a sentence on the screen.
            forfeited_credit_currency (str): ISO-4217 code for `forfeited_credit_minor`.
            outstanding_minor (int): Minor units owed (D-W15-13). Mixed currencies report the largest single-currency total,
                never a sum — adding minor units across currencies is the error.
            outstanding_currency (str): ISO 4217 code for `outstanding_minor`; empty when nothing is owed.
            blocked_by_balance (bool): True when the closure would be refused and the org suspended instead.
    """

    org_id: UUID
    org_type: str
    site_ids: list[UUID]
    reparented_org_ids: list[UUID]
    retained_domain_ids: list[UUID]
    app_ids: list[UUID]
    forfeited_credit_minor: int
    forfeited_credit_currency: str
    outstanding_minor: int
    outstanding_currency: str
    blocked_by_balance: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        org_type = self.org_type

        site_ids = []
        for site_ids_item_data in self.site_ids:
            site_ids_item = str(site_ids_item_data)
            site_ids.append(site_ids_item)

        reparented_org_ids = []
        for reparented_org_ids_item_data in self.reparented_org_ids:
            reparented_org_ids_item = str(reparented_org_ids_item_data)
            reparented_org_ids.append(reparented_org_ids_item)

        retained_domain_ids = []
        for retained_domain_ids_item_data in self.retained_domain_ids:
            retained_domain_ids_item = str(retained_domain_ids_item_data)
            retained_domain_ids.append(retained_domain_ids_item)

        app_ids = []
        for app_ids_item_data in self.app_ids:
            app_ids_item = str(app_ids_item_data)
            app_ids.append(app_ids_item)

        forfeited_credit_minor = self.forfeited_credit_minor

        forfeited_credit_currency = self.forfeited_credit_currency

        outstanding_minor = self.outstanding_minor

        outstanding_currency = self.outstanding_currency

        blocked_by_balance = self.blocked_by_balance

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "org_type": org_type,
                "site_ids": site_ids,
                "reparented_org_ids": reparented_org_ids,
                "retained_domain_ids": retained_domain_ids,
                "app_ids": app_ids,
                "forfeited_credit_minor": forfeited_credit_minor,
                "forfeited_credit_currency": forfeited_credit_currency,
                "outstanding_minor": outstanding_minor,
                "outstanding_currency": outstanding_currency,
                "blocked_by_balance": blocked_by_balance,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        org_type = d.pop("org_type")

        site_ids = []
        _site_ids = d.pop("site_ids")
        for site_ids_item_data in _site_ids:
            site_ids_item = UUID(site_ids_item_data)

            site_ids.append(site_ids_item)

        reparented_org_ids = []
        _reparented_org_ids = d.pop("reparented_org_ids")
        for reparented_org_ids_item_data in _reparented_org_ids:
            reparented_org_ids_item = UUID(reparented_org_ids_item_data)

            reparented_org_ids.append(reparented_org_ids_item)

        retained_domain_ids = []
        _retained_domain_ids = d.pop("retained_domain_ids")
        for retained_domain_ids_item_data in _retained_domain_ids:
            retained_domain_ids_item = UUID(retained_domain_ids_item_data)

            retained_domain_ids.append(retained_domain_ids_item)

        app_ids = []
        _app_ids = d.pop("app_ids")
        for app_ids_item_data in _app_ids:
            app_ids_item = UUID(app_ids_item_data)

            app_ids.append(app_ids_item)

        forfeited_credit_minor = d.pop("forfeited_credit_minor")

        forfeited_credit_currency = d.pop("forfeited_credit_currency")

        outstanding_minor = d.pop("outstanding_minor")

        outstanding_currency = d.pop("outstanding_currency")

        blocked_by_balance = d.pop("blocked_by_balance")

        closure_plan = cls(
            org_id=org_id,
            org_type=org_type,
            site_ids=site_ids,
            reparented_org_ids=reparented_org_ids,
            retained_domain_ids=retained_domain_ids,
            app_ids=app_ids,
            forfeited_credit_minor=forfeited_credit_minor,
            forfeited_credit_currency=forfeited_credit_currency,
            outstanding_minor=outstanding_minor,
            outstanding_currency=outstanding_currency,
            blocked_by_balance=blocked_by_balance,
        )

        closure_plan.additional_properties = d
        return closure_plan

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
