from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_customer_summary_state import AdminCustomerSummaryState

if TYPE_CHECKING:
    from ..models.admin_customer_service import AdminCustomerService
    from ..models.admin_money_amount import AdminMoneyAmount
    from ..models.organization import Organization


T = TypeVar("T", bound="AdminCustomerSummary")


@_attrs_define
class AdminCustomerSummary:
    """
    Attributes:
        org (Organization):
        owner_email (str):
        owner_name (str):
        site_count (int): Sites that are not deleted.
        plan_name (str): The org's active plan name (empty if none).
        mrr_minor (int):
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        state (AdminCustomerSummaryState): Has this customer bought anything — see the `state` filter.
        internal (bool): One of OUR orgs (internal
        services (list[AdminCustomerService]): The live plan subscriptions held, newest first — what they bought.
        domain_count (int): Registered domains held.
        server_count (int): Cloud servers not terminated.
        total_spent (list[AdminMoneyAmount]): Real money taken by a gateway in live mode, net of refunds, per currency
            (never wallet spend or test-mode payments). Empty when nothing was ever paid.
        last_paid_at (datetime.datetime | None):
        monthly_usd_minor (int | None): DAY-0024: monthly value of every active plan in USD minor units (yearly / 12,
            other currencies at the stored rate); null when a price has no rate.
        country (str): DAY-0024: ISO 3166-1 alpha-2 country of the org's billing address; empty when the org has no
            billing address.
        last_seen_at (datetime.datetime | None): DAY-0024: newest sign-in of any member of the org (cache over
            User.last_seen_at); null when nobody has signed in.
    """

    org: Organization
    owner_email: str
    owner_name: str
    site_count: int
    plan_name: str
    mrr_minor: int
    currency: str
    state: AdminCustomerSummaryState
    internal: bool
    services: list[AdminCustomerService]
    domain_count: int
    server_count: int
    total_spent: list[AdminMoneyAmount]
    last_paid_at: datetime.datetime | None
    monthly_usd_minor: int | None
    country: str
    last_seen_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org = self.org.to_dict()

        owner_email = self.owner_email

        owner_name = self.owner_name

        site_count = self.site_count

        plan_name = self.plan_name

        mrr_minor = self.mrr_minor

        currency = self.currency

        state = self.state.value

        internal = self.internal

        services = []
        for services_item_data in self.services:
            services_item = services_item_data.to_dict()
            services.append(services_item)

        domain_count = self.domain_count

        server_count = self.server_count

        total_spent = []
        for total_spent_item_data in self.total_spent:
            total_spent_item = total_spent_item_data.to_dict()
            total_spent.append(total_spent_item)

        last_paid_at: None | str
        if isinstance(self.last_paid_at, datetime.datetime):
            last_paid_at = self.last_paid_at.isoformat()
        else:
            last_paid_at = self.last_paid_at

        monthly_usd_minor: int | None
        monthly_usd_minor = self.monthly_usd_minor

        country = self.country

        last_seen_at: None | str
        if isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org": org,
                "owner_email": owner_email,
                "owner_name": owner_name,
                "site_count": site_count,
                "plan_name": plan_name,
                "mrr_minor": mrr_minor,
                "currency": currency,
                "state": state,
                "internal": internal,
                "services": services,
                "domain_count": domain_count,
                "server_count": server_count,
                "total_spent": total_spent,
                "last_paid_at": last_paid_at,
                "monthly_usd_minor": monthly_usd_minor,
                "country": country,
                "last_seen_at": last_seen_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_customer_service import AdminCustomerService  # noqa: PLC0415
        from ..models.admin_money_amount import AdminMoneyAmount  # noqa: PLC0415
        from ..models.organization import Organization  # noqa: PLC0415

        d = dict(src_dict)
        org = Organization.from_dict(d.pop("org"))

        owner_email = d.pop("owner_email")

        owner_name = d.pop("owner_name")

        site_count = d.pop("site_count")

        plan_name = d.pop("plan_name")

        mrr_minor = d.pop("mrr_minor")

        currency = d.pop("currency")

        state = AdminCustomerSummaryState(d.pop("state"))

        internal = d.pop("internal")

        services = []
        _services = d.pop("services")
        for services_item_data in _services:
            services_item = AdminCustomerService.from_dict(services_item_data)

            services.append(services_item)

        domain_count = d.pop("domain_count")

        server_count = d.pop("server_count")

        total_spent = []
        _total_spent = d.pop("total_spent")
        for total_spent_item_data in _total_spent:
            total_spent_item = AdminMoneyAmount.from_dict(total_spent_item_data)

            total_spent.append(total_spent_item)

        def _parse_last_paid_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_paid_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_paid_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_paid_at = _parse_last_paid_at(d.pop("last_paid_at"))

        def _parse_monthly_usd_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        monthly_usd_minor = _parse_monthly_usd_minor(d.pop("monthly_usd_minor"))

        country = d.pop("country")

        def _parse_last_seen_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at"))

        admin_customer_summary = cls(
            org=org,
            owner_email=owner_email,
            owner_name=owner_name,
            site_count=site_count,
            plan_name=plan_name,
            mrr_minor=mrr_minor,
            currency=currency,
            state=state,
            internal=internal,
            services=services,
            domain_count=domain_count,
            server_count=server_count,
            total_spent=total_spent,
            last_paid_at=last_paid_at,
            monthly_usd_minor=monthly_usd_minor,
            country=country,
            last_seen_at=last_seen_at,
        )

        admin_customer_summary.additional_properties = d
        return admin_customer_summary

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
