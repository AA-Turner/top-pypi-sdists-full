from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.compute_server_renewal_price_interval import ComputeServerRenewalPriceInterval

T = TypeVar("T", bound="ComputeServerRenewal")


@_attrs_define
class ComputeServerRenewal:
    """What happens to one machine when its term ends: the provider's contract for it, with **Zinn®'s** renewal switch,
    charge date and price over the top.

    Two clocks live here on purpose and they are not interchangeable. `renews_at` is the provider's: the date the
    machine LAPSES at them if nobody renews it. `charge_at` is ours: the date the customer's card is actually charged
    (`Subscription.current_period_end`, the only column the rebill sweep selects on). They drift apart by arithmetic - a
    monthly subscription period advances by a flat 30 days while the provider advances by a calendar month - so a client
    that renders the provider's date as "we will charge you on" states the wrong day.

    The provider's own `expectedRenewalPrice` is deliberately **not** here. It is what the provider charges Zinn® -
    wholesale, ex-VAT and in no stated currency - so it is neither the customer's price nor a figure any currency could
    be attached to. `price_amount_minor` + `price_currency` are what the customer will be charged.

        Attributes:
            contract_id (str): The provider's contract identifier.
            auto_renew (bool): Whether **Zinn®** will charge for this machine again — `Subscription.auto_renew` for the
                subscription that pays for it, reached through the paid order line. It is **not** the provider's flag: that is
                pinned to "hold" for the life of every machine and is never exposed to a customer, because it is a different
                company's decision about a contract between them and us. `false` when the machine has no Zinn® subscription at
                all, which is the honest answer — nothing will renew it.
            renew_by_hand (bool): Invoice me. `true` when the subscription still renews (`auto_renew` stays `true`) but
                nothing stored is charged: **Zinn®** invoices ahead of the renewal date and sends reminders, and the machine is
                only ended after the invoice goes unpaid. Turning renewal off sets this (`POST
                /v1/subscriptions/{subscriptionId}/auto-renew` with `false`); it never cancels the machine. `false` when there
                is no subscription.
            subscription_id (str): The subscription whose switch `auto_renew` reports, to send the customer to `POST
                /v1/subscriptions/{subscriptionId}/auto-renew`. `""` when the machine was provisioned outside a paid order
                (staff, comp, migration): there is then no switch to offer, and a client MUST say so rather than render a dead
                toggle.
            renews_at (str): **The provider's date** - when the machine lapses at them, as they state it, or `""` when they
                state none. Blank means "not stated" - never "never". It is what the "runs until X, powered off a day later,
                deleted six days after that" sentences are about, and it is **not** the date the customer is charged - use
                `charge_at` for that.
            charge_at (str): **Zinn®'s date** - when the customer's card is charged next, ISO-8601, or `""` when the machine
                has no Zinn® subscription. This is `Subscription.current_period_end`: the rebill sweep selects on it and nothing
                else, and a switched-off subscription expires on it. It is a different clock from `renews_at` and drifts further
                from it every period, so the two are never substituted for one another.
            price_amount_minor (int | None): What the customer will be charged at `charge_at`, in **integer minor units** of
                `price_currency`, taken from the subscription's captured price (a live subscriber keeps the price they were
                sold). `null` when the machine has no subscription - nothing will charge for it, so there is no figure, and a
                client must say so rather than render a zero.
            price_currency (str): The ISO-4217 code `price_amount_minor` is denominated in, or `""` when there is no
                subscription. Never rendered apart from the amount, and the amount never without it.
            price_interval (ComputeServerRenewalPriceInterval): How often `price_amount_minor` is charged - the
                subscription's own `interval` (`monthly` or `annual`), so a client says "per month" or "per year" from our fact
                and never assumes a month. `""` when there is no subscription. Distinct from `period`, which is the provider's
                cadence for its contract with us.
            period (str): The renewal cadence as the provider spells it, or `""`.
    """

    contract_id: str
    auto_renew: bool
    renew_by_hand: bool
    subscription_id: str
    renews_at: str
    charge_at: str
    price_amount_minor: int | None
    price_currency: str
    price_interval: ComputeServerRenewalPriceInterval
    period: str

    def to_dict(self) -> dict[str, Any]:
        contract_id = self.contract_id

        auto_renew = self.auto_renew

        renew_by_hand = self.renew_by_hand

        subscription_id = self.subscription_id

        renews_at = self.renews_at

        charge_at = self.charge_at

        price_amount_minor: int | None
        price_amount_minor = self.price_amount_minor

        price_currency = self.price_currency

        price_interval = self.price_interval.value

        period = self.period

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "contract_id": contract_id,
                "auto_renew": auto_renew,
                "renew_by_hand": renew_by_hand,
                "subscription_id": subscription_id,
                "renews_at": renews_at,
                "charge_at": charge_at,
                "price_amount_minor": price_amount_minor,
                "price_currency": price_currency,
                "price_interval": price_interval,
                "period": period,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        contract_id = d.pop("contract_id")

        auto_renew = d.pop("auto_renew")

        renew_by_hand = d.pop("renew_by_hand")

        subscription_id = d.pop("subscription_id")

        renews_at = d.pop("renews_at")

        charge_at = d.pop("charge_at")

        def _parse_price_amount_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        price_amount_minor = _parse_price_amount_minor(d.pop("price_amount_minor"))

        price_currency = d.pop("price_currency")

        price_interval = ComputeServerRenewalPriceInterval(d.pop("price_interval"))

        period = d.pop("period")

        compute_server_renewal = cls(
            contract_id=contract_id,
            auto_renew=auto_renew,
            renew_by_hand=renew_by_hand,
            subscription_id=subscription_id,
            renews_at=renews_at,
            charge_at=charge_at,
            price_amount_minor=price_amount_minor,
            price_currency=price_currency,
            price_interval=price_interval,
            period=period,
        )

        return compute_server_renewal
