from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ChangeSitePlanRequest")


@_attrs_define
class ChangeSitePlanRequest:
    """The plan to move to, and the figure the customer was shown.

    Attributes:
        plan_version_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        accept_refund_terms (bool | Unset): The customer's EXPRESS agreement that **refunds are issued as Zinn® credit**
            on their account, not to the original payment method. Asked once per organisation and wording version, before a
            payment outside the cart. `true`: the customer agreed; it is recorded. `false`: this client can ask; with no
            agreement on file the request is refused `422 REFUND_TERMS_REQUIRED` before anything is charged, so ask the
            customer and send the same request with `true`. Omitted: this client cannot ask; the payment goes on and the
            question comes at a later payment. A bill the organisation already owes (a renewal, metered use) is never
            refused for it, nor is adding credit or saving a card while one is open. ⛔ No schema `default` (a defaulted
            property becomes REQUIRED in the generated TypeScript).
        expected_total_minor (int | None | Unset): ⛔ **A money guard, not a convenience.** The figure the customer was
            actually shown, in minor units. The engine refuses `422` when its freshly-computed quote differs, so a price
            that moved between the page rendering and the button being pressed — an FX recompute, a catalogue edit, the
            period rolling — is never charged silently. Optional so a script may omit it deliberately; a dashboard always
            sends it.
        accept_domain_stop (bool | Unset): Send `true` once the customer has agreed that the domains in the option's
            `stops_domains` stop working. Without it such a change is refused with nothing changed or charged. Ignored when
            the plan stops no domain.
        gateway (None | str | Unset): The payment rail the customer picked, from `getPaymentOptions`. Omit it (or send
            `null`) for "no preference", which follows the payment method the organization would be charged on anyway — the
            unchanged behaviour every script and the whole reseller path rely on.

            ⛔ Its absence is why a customer upgrading before they had ever entered a card saw **"Failed —
            no_payment_method"**: with no rail the charge follows the organization's default, which is the card gateway even
            for an organization that holds no card, so nothing could ever settle. A rail this change cannot be settled on is
            a `422` naming the ones that can — validated against the same list the picker is built from, so a screen can
            never offer a method the charge refuses. Example: paypal.
        prompt_source (str | Unset): The in-app offer that led here, as `offer:<offer key>@<placement>` (written by the
            dashboard when a customer clicks an offer). Optional; blank means none. Kept on the order it produces, once: a
            retried request that returns the same order never re-attributes it. Any other shape is a `422`. Example:
            offer:agency@offer_panel.
        choose_method (bool | Unset): "Pay another way". Absent means false. When the change costs money, nothing is
            charged: the answer is `422 PAYMENT_METHOD_REQUIRED` with `error.payment` naming this change's order, so the
            payment step (card, PayPal, crypto, account credit) opens on it. Once that order is paid, repeat the same
            request: it replays the paid order and applies the plan, never a second charge. A change that costs nothing
            ignores it.

            A stored card whose bank asks for confirmation (3-D Secure) answers the same `422` on the same order, with a
            sentence saying the bank needs confirming.
    """

    plan_version_id: UUID
    accept_refund_terms: bool | Unset = UNSET
    expected_total_minor: int | None | Unset = UNSET
    accept_domain_stop: bool | Unset = UNSET
    gateway: None | str | Unset = UNSET
    prompt_source: str | Unset = UNSET
    choose_method: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        plan_version_id = str(self.plan_version_id)

        accept_refund_terms = self.accept_refund_terms

        expected_total_minor: int | None | Unset
        if isinstance(self.expected_total_minor, Unset):
            expected_total_minor = UNSET
        else:
            expected_total_minor = self.expected_total_minor

        accept_domain_stop = self.accept_domain_stop

        gateway: None | str | Unset
        if isinstance(self.gateway, Unset):
            gateway = UNSET
        else:
            gateway = self.gateway

        prompt_source = self.prompt_source

        choose_method = self.choose_method

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_version_id": plan_version_id,
            }
        )
        if accept_refund_terms is not UNSET:
            field_dict["accept_refund_terms"] = accept_refund_terms
        if expected_total_minor is not UNSET:
            field_dict["expected_total_minor"] = expected_total_minor
        if accept_domain_stop is not UNSET:
            field_dict["accept_domain_stop"] = accept_domain_stop
        if gateway is not UNSET:
            field_dict["gateway"] = gateway
        if prompt_source is not UNSET:
            field_dict["prompt_source"] = prompt_source
        if choose_method is not UNSET:
            field_dict["choose_method"] = choose_method

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_version_id = UUID(d.pop("plan_version_id"))

        accept_refund_terms = d.pop("accept_refund_terms", UNSET)

        def _parse_expected_total_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        expected_total_minor = _parse_expected_total_minor(d.pop("expected_total_minor", UNSET))

        accept_domain_stop = d.pop("accept_domain_stop", UNSET)

        def _parse_gateway(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        gateway = _parse_gateway(d.pop("gateway", UNSET))

        prompt_source = d.pop("prompt_source", UNSET)

        choose_method = d.pop("choose_method", UNSET)

        change_site_plan_request = cls(
            plan_version_id=plan_version_id,
            accept_refund_terms=accept_refund_terms,
            expected_total_minor=expected_total_minor,
            accept_domain_stop=accept_domain_stop,
            gateway=gateway,
            prompt_source=prompt_source,
            choose_method=choose_method,
        )

        return change_site_plan_request
