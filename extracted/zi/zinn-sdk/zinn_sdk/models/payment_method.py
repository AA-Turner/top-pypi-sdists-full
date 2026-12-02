from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.payment_method_gateway import PaymentMethodGateway
from ..models.payment_method_removal_blocked_by import PaymentMethodRemovalBlockedBy
from ..models.payment_method_role import PaymentMethodRole
from ..models.payment_method_status import PaymentMethodStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.payment_method_removal_ends_auto_renew_item import PaymentMethodRemovalEndsAutoRenewItem


T = TypeVar("T", bound="PaymentMethod")


@_attrs_define
class PaymentMethod:
    """A stored mandate — the gateway-side consent Zinn® may charge off-session. Only display-safe fields are exposed; the
    gateway `customer_ref`/`method_token` are engine secrets and are never returned (CLAUDE.md §2.4).

        Attributes:
            id (UUID):
            gateway (PaymentMethodGateway): The rail holding the mandate. Crypto (NOWPayments) is absent by design — it has
                no mandate primitive, so those customers are invoiced ahead rather than rebilled (ADR 0011 §6). Example: stripe.
            status (PaymentMethodStatus): Only `active` is chargeable; `pending` means the gateway has not confirmed it yet.
                Example: active.
            role (PaymentMethodRole): Which job this mandate does for the **organisation**. `primary` is charged first;
                `backup` is charged immediately if the primary declines; `""` is simply stored.

                ⛔ Replaced `is_default` on 2026-08-22 (owner ruling). That flag was unique per `(org, gateway)`, so an account
                could hold three simultaneous "defaults" — one per rail — and there was no expressible answer to *"which card
                pays my invoice?"*. Exactly one `primary` and at most one `backup` exist per organisation. Example: primary.
            removal_blocked_by (PaymentMethodRemovalBlockedBy): Empty when this method may be removed. Otherwise the
                obligation that keeps the **floor** binding: this is the account's last operational way to pay and the named
                thing is still going to charge it, so `DELETE` will answer `409`.

                ⭐ Computed by the engine, never inferred by a client. The rule needs the subscription table, the ad-hoc
                schedule, the reseller programme **and** the crypto election — a client guessing from list length would disable
                the button for a customer who has cancelled everything and is entitled to remove their card.
            removal_ends_auto_renew (list[PaymentMethodRemovalEndsAutoRenewItem]): The subscriptions that stop renewing
                **automatically** if this method is removed (P6c-010). Non-empty only when removal is allowed (the crypto
                election or a stored method that cannot be charged off-session survives) and this is the account's only
                chargeable mandate: those renewals move to invoice-ahead, so the customer is e-mailed an invoice before each one
                and pays it by hand. The confirm dialog lists them with their renewal dates.
            method_type (str): The gateway's own name for what kind of mandate this is — Stripe's `PaymentMethod.type`
                (`card`, `sepa_debit`, `klarna`, `kakao_pay`, …). Empty on a rail that does not type its mandates (PayPal
                billing agreements). Example: card.
            can_auto_renew (bool): Whether this mandate can be charged **off-session**, i.e. whether a renewal can be taken
                without the customer present. `false` means the subscription renews **manually**: the customer is invoiced
                ahead, reminded on the dunning ladder, and the service is suspended if the invoice goes unpaid — exactly as for
                a crypto-only customer who holds no mandate at all (ADR 0011 §6).

                ⛔ Read this rather than inferring it from `method_type`. The capability table is the engine's, it is
                deliberately conservative, and it is corrected by the gateway when a real charge is refused for reuse — a
                client-side copy of the list would drift from the rule the rebill sweep actually applies. Example: True.
            brand (str):  Example: visa.
            last4 (str):  Example: 4242.
            created_at (datetime.datetime):
            exp_month (int | None | Unset):  Example: 12.
            exp_year (int | None | Unset):  Example: 2030.
            holder_name (str | Unset):
            confirmed_at (datetime.datetime | None | Unset): When the gateway confirmed the mandate. Null while `pending`.
    """

    id: UUID
    gateway: PaymentMethodGateway
    status: PaymentMethodStatus
    role: PaymentMethodRole
    removal_blocked_by: PaymentMethodRemovalBlockedBy
    removal_ends_auto_renew: list[PaymentMethodRemovalEndsAutoRenewItem]
    method_type: str
    can_auto_renew: bool
    brand: str
    last4: str
    created_at: datetime.datetime
    exp_month: int | None | Unset = UNSET
    exp_year: int | None | Unset = UNSET
    holder_name: str | Unset = UNSET
    confirmed_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        gateway = self.gateway.value

        status = self.status.value

        role = self.role.value

        removal_blocked_by = self.removal_blocked_by.value

        removal_ends_auto_renew = []
        for removal_ends_auto_renew_item_data in self.removal_ends_auto_renew:
            removal_ends_auto_renew_item = removal_ends_auto_renew_item_data.to_dict()
            removal_ends_auto_renew.append(removal_ends_auto_renew_item)

        method_type = self.method_type

        can_auto_renew = self.can_auto_renew

        brand = self.brand

        last4 = self.last4

        created_at = self.created_at.isoformat()

        exp_month: int | None | Unset
        if isinstance(self.exp_month, Unset):
            exp_month = UNSET
        else:
            exp_month = self.exp_month

        exp_year: int | None | Unset
        if isinstance(self.exp_year, Unset):
            exp_year = UNSET
        else:
            exp_year = self.exp_year

        holder_name = self.holder_name

        confirmed_at: None | str | Unset
        if isinstance(self.confirmed_at, Unset):
            confirmed_at = UNSET
        elif isinstance(self.confirmed_at, datetime.datetime):
            confirmed_at = self.confirmed_at.isoformat()
        else:
            confirmed_at = self.confirmed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "gateway": gateway,
                "status": status,
                "role": role,
                "removal_blocked_by": removal_blocked_by,
                "removal_ends_auto_renew": removal_ends_auto_renew,
                "method_type": method_type,
                "can_auto_renew": can_auto_renew,
                "brand": brand,
                "last4": last4,
                "created_at": created_at,
            }
        )
        if exp_month is not UNSET:
            field_dict["exp_month"] = exp_month
        if exp_year is not UNSET:
            field_dict["exp_year"] = exp_year
        if holder_name is not UNSET:
            field_dict["holder_name"] = holder_name
        if confirmed_at is not UNSET:
            field_dict["confirmed_at"] = confirmed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.payment_method_removal_ends_auto_renew_item import PaymentMethodRemovalEndsAutoRenewItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        gateway = PaymentMethodGateway(d.pop("gateway"))

        status = PaymentMethodStatus(d.pop("status"))

        role = PaymentMethodRole(d.pop("role"))

        removal_blocked_by = PaymentMethodRemovalBlockedBy(d.pop("removal_blocked_by"))

        removal_ends_auto_renew = []
        _removal_ends_auto_renew = d.pop("removal_ends_auto_renew")
        for removal_ends_auto_renew_item_data in _removal_ends_auto_renew:
            removal_ends_auto_renew_item = PaymentMethodRemovalEndsAutoRenewItem.from_dict(
                removal_ends_auto_renew_item_data
            )

            removal_ends_auto_renew.append(removal_ends_auto_renew_item)

        method_type = d.pop("method_type")

        can_auto_renew = d.pop("can_auto_renew")

        brand = d.pop("brand")

        last4 = d.pop("last4")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_exp_month(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        exp_month = _parse_exp_month(d.pop("exp_month", UNSET))

        def _parse_exp_year(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        exp_year = _parse_exp_year(d.pop("exp_year", UNSET))

        holder_name = d.pop("holder_name", UNSET)

        def _parse_confirmed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                confirmed_at_type_0 = datetime.datetime.fromisoformat(data)

                return confirmed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        confirmed_at = _parse_confirmed_at(d.pop("confirmed_at", UNSET))

        payment_method = cls(
            id=id,
            gateway=gateway,
            status=status,
            role=role,
            removal_blocked_by=removal_blocked_by,
            removal_ends_auto_renew=removal_ends_auto_renew,
            method_type=method_type,
            can_auto_renew=can_auto_renew,
            brand=brand,
            last4=last4,
            created_at=created_at,
            exp_month=exp_month,
            exp_year=exp_year,
            holder_name=holder_name,
            confirmed_at=confirmed_at,
        )

        payment_method.additional_properties = d
        return payment_method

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
