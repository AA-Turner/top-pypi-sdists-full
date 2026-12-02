from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.subscription_billing_rail import SubscriptionBillingRail
from ..models.subscription_interval import SubscriptionInterval
from ..models.subscription_kind import SubscriptionKind
from ..models.subscription_status import SubscriptionStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount
    from ..models.subscription_arrears import SubscriptionArrears
    from ..models.subscription_entitlements import SubscriptionEntitlements
    from ..models.subscription_included_domains_locked_item import SubscriptionIncludedDomainsLockedItem
    from ..models.subscription_plan_ref import SubscriptionPlanRef
    from ..models.subscription_sites import SubscriptionSites


T = TypeVar("T", bound="AdminSubscription")


@_attrs_define
class AdminSubscription:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SubscriptionStatus): A subscription's lifecycle state (docs/05 §1).
        plan (SubscriptionPlanRef): The pinned plan version a subscription was sold (a purchase-time snapshot).
        price (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
        interval (SubscriptionInterval):
        entitlements (SubscriptionEntitlements): The resolved entitlements captured at purchase (feature/quota map).
        current_period_start (datetime.datetime):
        current_period_end (datetime.datetime):
        auto_renew (bool): Whether this subscription charges again at `current_period_end`. `false` does not mean it has
            ended: it runs to the end of the period already paid for and is then `expired`. Changed with `POST
            /v1/subscriptions/{subscriptionId}/auto-renew` — the only renewal flag a customer can move.
        started_at (datetime.datetime):
        created_at (datetime.datetime):
        comp_indefinite (bool): Whether this subscription never bills (an open-ended comp / the internal plan).
        kind (SubscriptionKind | Unset): What this subscription pays for. `plan` is a hosting (or other) plan; `item`
            bills one machine or managed database bought on its own order line.

            ⚖️ **An org may hold ANY NUMBER of live `plan` subscriptions** — several on the same product line included
            (owner ruling 2026-09-28, ADR 0036). Buying a plan never cancels another; only an explicit plan change or an
            order naming `replaces_subscription_id` replaces one. So a client lists every live `plan` row rather than
            picking one.
        billing_rail (SubscriptionBillingRail | Unset): **Which clock decides when this subscription is charged**
            (W41-G, ADR 0029). `engine` is the default and is what ADR 0011 describes: the engine decides money is due,
            mints an order and charges off-session. `paypal` means the customer approved a PayPal subscription agreement and
            PayPal drives the *timing* — the engine still owns what is owed, tax, entitlements, dunning and suspension.

            ⛔ A client must branch on this. `POST /v1/subscriptions/{subscriptionId}/prepay` is refused on the `paypal`
            rail, because extending the engine's period while PayPal went on charging its own schedule would bill the
            customer twice for the same months.
        payment_method_id (None | Unset | UUID): DAY-0031: the saved card the customer chose to pay this plan (set with
            `POST /v1/subscriptions/{subscriptionId}/renewal-method`); null = the account's primary card.
        canceled_at (datetime.datetime | None | Unset):
        updated_at (datetime.datetime | Unset):
        periods_owed (int | Unset): How many whole billing periods must still be paid before this subscription may
            resume — every missed period **and** the current one (W43-107, owner ruling 2026-09-15). `0` when it is paid
            through a future date. A payment for one old period never reinstates a subscription that owes several, whichever
            way it is paid (card, crypto, bank transfer or a staff-applied credit): each renewal order settles one period
            and the next is issued at once, and the service resumes only when the last one is paid. While this is above
            zero, `POST /v1/subscriptions/{subscriptionId}/prepay` accepts only `periods >= periods_owed` (pay everything
            owed) and answers `422` with code `ARREARS_OUTSTANDING` for fewer.
        arrears (None | SubscriptionArrears | Unset): What is still owed and what the last payment covered; `null` when
            nothing is owed.
        comped (bool | Unset): `true` when staff have comped this subscription indefinitely: it bills nothing, so there
            is nothing to renew or pay in advance (`GET /v1/subscriptions/{subscriptionId}/prepay-quote` answers `422
            NOT_PREPAYABLE`). A client hides "pay in advance" for it — and for a zero-priced plan — instead of asking for a
            quote it knows will be refused (s1014 DASHBUDGET).
        included_domains_locked (list[SubscriptionIncludedDomainsLockedItem] | Unset): Domains claimed free with this
            yearly plan whose 12-month stay is still running (P1-102). Turning renewal off or cancelling never deletes or
            suspends them: each keeps working and stays with us until `locked_until`; to move one earlier the customer pays
            `release` (its normal first-year price) from Zinn® credit via `POST /v1/domains/{domainId}/included-release`.
            Empty when nothing is held.
        sites (SubscriptionSites | Unset): How many sites draw on this plan (every site holding a slot: not failed and
            not being removed) and the first few of their addresses, ordered by site name (P2-113), so several plans with
            the same name can be told apart on the plan picker. The list carries at most three; `count` is the full number.
        free_until (datetime.datetime | None | Unset): No recurring charge is due before this instant (a fixed free
            window). Null on an ordinary subscription.
        granted_by (str | Unset): The staff actor who applied the grant (`user:<id>`); blank if purchased.
        grant_reason (str | Unset): Why the grant was made (staff free-text).
    """

    id: UUID
    org_id: UUID
    status: SubscriptionStatus
    plan: SubscriptionPlanRef
    price: MoneyAmount
    interval: SubscriptionInterval
    entitlements: SubscriptionEntitlements
    current_period_start: datetime.datetime
    current_period_end: datetime.datetime
    auto_renew: bool
    started_at: datetime.datetime
    created_at: datetime.datetime
    comp_indefinite: bool
    kind: SubscriptionKind | Unset = UNSET
    billing_rail: SubscriptionBillingRail | Unset = UNSET
    payment_method_id: None | Unset | UUID = UNSET
    canceled_at: datetime.datetime | None | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    periods_owed: int | Unset = UNSET
    arrears: None | SubscriptionArrears | Unset = UNSET
    comped: bool | Unset = UNSET
    included_domains_locked: list[SubscriptionIncludedDomainsLockedItem] | Unset = UNSET
    sites: SubscriptionSites | Unset = UNSET
    free_until: datetime.datetime | None | Unset = UNSET
    granted_by: str | Unset = UNSET
    grant_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.subscription_arrears import SubscriptionArrears  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        status = self.status.value

        plan = self.plan.to_dict()

        price = self.price.to_dict()

        interval = self.interval.value

        entitlements = self.entitlements.to_dict()

        current_period_start = self.current_period_start.isoformat()

        current_period_end = self.current_period_end.isoformat()

        auto_renew = self.auto_renew

        started_at = self.started_at.isoformat()

        created_at = self.created_at.isoformat()

        comp_indefinite = self.comp_indefinite

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        billing_rail: str | Unset = UNSET
        if not isinstance(self.billing_rail, Unset):
            billing_rail = self.billing_rail.value

        payment_method_id: None | str | Unset
        if isinstance(self.payment_method_id, Unset):
            payment_method_id = UNSET
        elif isinstance(self.payment_method_id, UUID):
            payment_method_id = str(self.payment_method_id)
        else:
            payment_method_id = self.payment_method_id

        canceled_at: None | str | Unset
        if isinstance(self.canceled_at, Unset):
            canceled_at = UNSET
        elif isinstance(self.canceled_at, datetime.datetime):
            canceled_at = self.canceled_at.isoformat()
        else:
            canceled_at = self.canceled_at

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        periods_owed = self.periods_owed

        arrears: dict[str, Any] | None | Unset
        if isinstance(self.arrears, Unset):
            arrears = UNSET
        elif isinstance(self.arrears, SubscriptionArrears):
            arrears = self.arrears.to_dict()
        else:
            arrears = self.arrears

        comped = self.comped

        included_domains_locked: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.included_domains_locked, Unset):
            included_domains_locked = []
            for included_domains_locked_item_data in self.included_domains_locked:
                included_domains_locked_item = included_domains_locked_item_data.to_dict()
                included_domains_locked.append(included_domains_locked_item)

        sites: dict[str, Any] | Unset = UNSET
        if not isinstance(self.sites, Unset):
            sites = self.sites.to_dict()

        free_until: None | str | Unset
        if isinstance(self.free_until, Unset):
            free_until = UNSET
        elif isinstance(self.free_until, datetime.datetime):
            free_until = self.free_until.isoformat()
        else:
            free_until = self.free_until

        granted_by = self.granted_by

        grant_reason = self.grant_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "status": status,
                "plan": plan,
                "price": price,
                "interval": interval,
                "entitlements": entitlements,
                "current_period_start": current_period_start,
                "current_period_end": current_period_end,
                "auto_renew": auto_renew,
                "started_at": started_at,
                "created_at": created_at,
                "comp_indefinite": comp_indefinite,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if billing_rail is not UNSET:
            field_dict["billing_rail"] = billing_rail
        if payment_method_id is not UNSET:
            field_dict["payment_method_id"] = payment_method_id
        if canceled_at is not UNSET:
            field_dict["canceled_at"] = canceled_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if periods_owed is not UNSET:
            field_dict["periods_owed"] = periods_owed
        if arrears is not UNSET:
            field_dict["arrears"] = arrears
        if comped is not UNSET:
            field_dict["comped"] = comped
        if included_domains_locked is not UNSET:
            field_dict["included_domains_locked"] = included_domains_locked
        if sites is not UNSET:
            field_dict["sites"] = sites
        if free_until is not UNSET:
            field_dict["free_until"] = free_until
        if granted_by is not UNSET:
            field_dict["granted_by"] = granted_by
        if grant_reason is not UNSET:
            field_dict["grant_reason"] = grant_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415
        from ..models.subscription_arrears import SubscriptionArrears  # noqa: PLC0415
        from ..models.subscription_entitlements import SubscriptionEntitlements  # noqa: PLC0415
        from ..models.subscription_included_domains_locked_item import SubscriptionIncludedDomainsLockedItem  # noqa: PLC0415
        from ..models.subscription_plan_ref import SubscriptionPlanRef  # noqa: PLC0415
        from ..models.subscription_sites import SubscriptionSites  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        status = SubscriptionStatus(d.pop("status"))

        plan = SubscriptionPlanRef.from_dict(d.pop("plan"))

        price = MoneyAmount.from_dict(d.pop("price"))

        interval = SubscriptionInterval(d.pop("interval"))

        entitlements = SubscriptionEntitlements.from_dict(d.pop("entitlements"))

        current_period_start = datetime.datetime.fromisoformat(d.pop("current_period_start"))

        current_period_end = datetime.datetime.fromisoformat(d.pop("current_period_end"))

        auto_renew = d.pop("auto_renew")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        comp_indefinite = d.pop("comp_indefinite")

        _kind = d.pop("kind", UNSET)
        kind: SubscriptionKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = SubscriptionKind(_kind)

        _billing_rail = d.pop("billing_rail", UNSET)
        billing_rail: SubscriptionBillingRail | Unset
        if isinstance(_billing_rail, Unset):
            billing_rail = UNSET
        else:
            billing_rail = SubscriptionBillingRail(_billing_rail)

        def _parse_payment_method_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                payment_method_id_type_0 = UUID(data)

                return payment_method_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        payment_method_id = _parse_payment_method_id(d.pop("payment_method_id", UNSET))

        def _parse_canceled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                canceled_at_type_0 = datetime.datetime.fromisoformat(data)

                return canceled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        canceled_at = _parse_canceled_at(d.pop("canceled_at", UNSET))

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        periods_owed = d.pop("periods_owed", UNSET)

        def _parse_arrears(data: object) -> None | SubscriptionArrears | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                arrears_type_0 = SubscriptionArrears.from_dict(data)

                return arrears_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SubscriptionArrears | Unset, data)

        arrears = _parse_arrears(d.pop("arrears", UNSET))

        comped = d.pop("comped", UNSET)

        _included_domains_locked = d.pop("included_domains_locked", UNSET)
        included_domains_locked: list[SubscriptionIncludedDomainsLockedItem] | Unset = UNSET
        if _included_domains_locked is not UNSET:
            included_domains_locked = []
            for included_domains_locked_item_data in _included_domains_locked:
                included_domains_locked_item = SubscriptionIncludedDomainsLockedItem.from_dict(
                    included_domains_locked_item_data
                )

                included_domains_locked.append(included_domains_locked_item)

        _sites = d.pop("sites", UNSET)
        sites: SubscriptionSites | Unset
        if isinstance(_sites, Unset):
            sites = UNSET
        else:
            sites = SubscriptionSites.from_dict(_sites)

        def _parse_free_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                free_until_type_0 = datetime.datetime.fromisoformat(data)

                return free_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        free_until = _parse_free_until(d.pop("free_until", UNSET))

        granted_by = d.pop("granted_by", UNSET)

        grant_reason = d.pop("grant_reason", UNSET)

        admin_subscription = cls(
            id=id,
            org_id=org_id,
            status=status,
            plan=plan,
            price=price,
            interval=interval,
            entitlements=entitlements,
            current_period_start=current_period_start,
            current_period_end=current_period_end,
            auto_renew=auto_renew,
            started_at=started_at,
            created_at=created_at,
            comp_indefinite=comp_indefinite,
            kind=kind,
            billing_rail=billing_rail,
            payment_method_id=payment_method_id,
            canceled_at=canceled_at,
            updated_at=updated_at,
            periods_owed=periods_owed,
            arrears=arrears,
            comped=comped,
            included_domains_locked=included_domains_locked,
            sites=sites,
            free_until=free_until,
            granted_by=granted_by,
            grant_reason=grant_reason,
        )

        admin_subscription.additional_properties = d
        return admin_subscription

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
