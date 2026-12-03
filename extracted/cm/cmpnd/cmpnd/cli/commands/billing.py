"""Your own Pro subscription (customer-facing).

A user pays for Pro, never an org. `cmpnd billing show` shows your plan, your
subscription (its status, whether it is cancelling and when the paid period
ends), the organizations whose plan your subscription sets, and whether you may
upgrade (/api/v1/account/billing). You buy and manage Pro with the rest of
`cmpnd billing`: `accept` shows the price and terms and records your explicit
acceptance (with `--no-auto-renew` to buy one paid period that ends without
renewing), `checkout` prints the URL of Stripe's payment page, `portal` prints
a link to Stripe's customer portal, and `cancel` and `resume` stop or restore
renewal at the end of the paid period. Serve records each change once Stripe
confirms it, so `show` reflects it a moment later.

These routes act on the key's user, whichever organization the key belongs to.
Always registered (no env gate); the server is the authority.
"""

from __future__ import annotations

import sys
from argparse import ArgumentParser, _SubParsersAction
from typing import Any

from .. import api_client


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("billing", help="Your plan and Pro subscription")
    sub = parser.add_subparsers(dest="billing_action")
    show = sub.add_parser("show", help="Show your plan, your subscription and the organizations it pays for")
    show.set_defaults(func=handle_billing_show)
    accept = sub.add_parser("accept", help="Show the Pro price and terms and accept them, before checkout")
    accept.add_argument(
        "--yes", action="store_true", help="Accept without the prompt (required when not on a terminal)"
    )
    accept.add_argument(
        "--no-auto-renew",
        dest="auto_renew",
        action="store_false",
        help="Buy one paid period: Pro ends with it and nothing more is charged",
    )
    accept.set_defaults(func=handle_billing_accept)
    checkout = sub.add_parser("checkout", help="Print the URL of Stripe's payment page for Pro")
    checkout.set_defaults(func=handle_billing_checkout)
    portal = sub.add_parser("portal", help="Print a link to Stripe's portal: card, invoices, cancellation")
    portal.set_defaults(func=handle_billing_portal)
    cancel = sub.add_parser("cancel", help="Cancel Pro at the end of the paid period")
    cancel.set_defaults(func=handle_billing_cancel)
    resume = sub.add_parser("resume", help="Keep a cancelled Pro subscription renewing")
    resume.set_defaults(func=handle_billing_resume)


def handle_billing_show(client: api_client.ApiClient, _args: Any) -> Any:
    """Your plan, your subscription or null, the orgs it pays for, and whether you may upgrade."""
    return client.get("/api/v1/account/billing")


def describe_offer(offer: dict[str, Any], auto_renew: bool = True) -> str:
    """The facts a user reads before accepting: the price, the renewal choice, then each disclosure."""
    price = offer.get("price") or {}
    amount = int(price.get("unit_amount", 0))
    interval = price.get("interval", "")
    plan = str(offer.get("plan", "")).capitalize()
    lines = [
        f"Cmpnd {plan}: {amount // 100}.{amount % 100:02d} {str(price.get('currency', '')).upper()} per {interval}.",
        f"Renews each {interval} until you cancel."
        if auto_renew
        else f"Renewal off: you buy one {interval}, then {plan} ends and nothing more is charged.",
    ]
    lines.extend(str(d) for d in offer.get("disclosures") or [])
    terms = f"Terms version: {offer.get('terms_version', '')}"
    if offer.get("terms_provisional"):
        terms += " (provisional: the Terms are a draft)"
    lines.append(terms)
    return "\n".join(lines)


def handle_billing_accept(client: api_client.ApiClient, args: Any) -> Any:
    """Show the current offer, ask for an explicit yes, and record the acceptance."""
    offer = client.get("/api/v1/account/billing/offer")
    auto_renew = bool(getattr(args, "auto_renew", True))
    text = describe_offer(offer, auto_renew)
    if not getattr(args, "yes", False):
        if not sys.stdin.isatty():
            raise api_client.CliError(f"{text}\n\nRe-run with --yes to accept these terms.")
        print(text)
        if input("Type 'yes' to accept these terms: ").strip().lower() != "yes":
            raise api_client.CliError("not accepted.")
    body = {
        "accepted": True,
        "auto_renew": auto_renew,
        "plan": offer.get("plan"),
        "terms_version": offer.get("terms_version"),
        "price": offer.get("price"),
    }
    return client.post("/api/v1/account/billing/acceptance", json=body)


def handle_billing_checkout(client: api_client.ApiClient, _args: Any) -> Any:
    """Start the upgrade and answer the URL of Stripe's payment page."""
    return client.post("/api/v1/account/billing/checkout")


def handle_billing_portal(client: api_client.ApiClient, _args: Any) -> Any:
    """Answer a short-lived link to Stripe's customer portal."""
    return client.post("/api/v1/account/billing/portal")


def handle_billing_cancel(client: api_client.ApiClient, _args: Any) -> Any:
    """Cancel at the end of the paid period. Serve records it once Stripe confirms."""
    return client.post("/api/v1/account/billing/cancel")


def handle_billing_resume(client: api_client.ApiClient, _args: Any) -> Any:
    """Clear a cancellation before the paid period ends. Serve records it once Stripe confirms."""
    return client.post("/api/v1/account/billing/resume")
