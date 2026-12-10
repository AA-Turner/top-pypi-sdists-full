"""Auth commands: who the key belongs to, the caller's notification settings, and the Terms of Service."""

from __future__ import annotations

import argparse
import sys
import urllib.parse
from argparse import ArgumentParser, _SubParsersAction
from typing import Any

from .. import api_client, credentials

_NOTIFICATION_SETTINGS = "/api/v1/auth/notification-settings"
_NOTIFICATION_EMAIL = "/api/v1/auth/notification-email"
_TERMS = "/api/v1/auth/terms"


def register(subparsers: _SubParsersAction[ArgumentParser]) -> None:
    parser = subparsers.add_parser("auth", help="Authentication info")
    # `cmpnd auth` with no subcommand resolves to `me` — the only useful
    # action today, and what every help text and README example implies.
    parser.set_defaults(func=handle_me)
    sub = parser.add_subparsers(dest="action")
    me = sub.add_parser("me", help="Show current user and the organization the key is bound to")
    me.set_defaults(func=handle_me)

    # Notification settings belong to you, in every org you belong to. Auth
    # mail, such as a password reset, always arrives and has no setting.
    notifications = sub.add_parser(
        "notifications",
        help="Show your notification settings, or turn a topic's email on or off",
    )
    notifications.set_defaults(func=handle_notifications)
    nsub = notifications.add_subparsers(dest="notifications_action")
    listed = nsub.add_parser("list", help="List the topics you can turn off and whether you get each one's email")
    listed.set_defaults(func=handle_notifications)
    update = nsub.add_parser("update", help="Turn email for a topic on or off, e.g. `optimizations --email off`")
    update.add_argument("topic", help="Topic, from `cmpnd auth notifications list`")
    update.add_argument("--email", choices=("on", "off"), required=True, help="Whether you get the topic's email")
    update.set_defaults(func=handle_notifications_update)
    # Notification email goes to one of your verified addresses. Account mail
    # always goes to the address you sign in with.
    email = nsub.add_parser(
        "email",
        help="Show where your notification email goes, or send it to another of your verified addresses",
    )
    email.add_argument(
        "address", nargs="?", help="One of the verified addresses `cmpnd auth notifications email` lists"
    )
    email.set_defaults(func=handle_notifications_email)

    # The Terms of Service you agree to when you use the platform.
    terms = sub.add_parser("terms", help="Show the Terms of Service and whether you accepted them, or accept them")
    terms.set_defaults(func=handle_terms)
    tsub = terms.add_subparsers(dest="terms_action")
    shown = tsub.add_parser("show", help="Show the current Terms version, where to read it, and what you accepted")
    shown.set_defaults(func=handle_terms)
    accept = tsub.add_parser("accept", help="Accept the current Terms of Service")
    accept.add_argument(
        "--yes", action="store_true", help="Accept without the prompt (required when not on a terminal)"
    )
    accept.set_defaults(func=handle_terms_accept)


def handle_me(client: api_client.ApiClient, _args: Any) -> Any:
    info = client.get("/api/v1/auth/me")
    # The response names the org the key is bound to. When the key is a stored
    # one whose org was never recorded, record it now.
    if isinstance(info, dict):
        credentials.bind_unresolved_org(client._endpoint, client._api_key, info.get("organization"))
    return info


def handle_notifications(client: api_client.ApiClient, _args: Any) -> Any:
    """List every topic you can turn off and whether you get its email."""
    return client.get(_NOTIFICATION_SETTINGS)


def handle_notifications_update(client: api_client.ApiClient, args: argparse.Namespace) -> Any:
    """Turn email for one topic on or off for you."""
    topic = urllib.parse.quote(args.topic, safe="")
    return client.put(f"{_NOTIFICATION_SETTINGS}/{topic}", json={"email": args.email == "on"})


def handle_notifications_email(client: api_client.ApiClient, args: argparse.Namespace) -> Any:
    """Show where your notification email goes, or send it to another verified address."""
    if args.address is None:
        return client.get(_NOTIFICATION_EMAIL)
    return client.put(_NOTIFICATION_EMAIL, json={"address": args.address})


def handle_terms(client: api_client.ApiClient, _args: Any) -> Any:
    """The current Terms version, where it is served, and the version you accepted last."""
    return client.get(_TERMS)


def describe_terms(client: api_client.ApiClient, terms: dict[str, Any]) -> str:
    """Where to read the Terms you are about to accept, and their version."""
    url = f"{client._endpoint.rstrip('/')}{terms.get('path', '')}"
    return f"Cmpnd Terms of Service, version {terms.get('version', '')}: {url}"


def handle_terms_accept(client: api_client.ApiClient, args: Any) -> Any:
    """Show where to read the current Terms, ask for an explicit yes, and record the acceptance."""
    terms = client.get(_TERMS)
    text = describe_terms(client, terms)
    if not getattr(args, "yes", False):
        if not sys.stdin.isatty():
            raise api_client.CliError(f"{text}\n\nRe-run with --yes to accept these Terms.")
        print(text)
        if input("Type 'yes' to accept these Terms: ").strip().lower() != "yes":
            raise api_client.CliError("not accepted.")
    return client.post(_TERMS, json={"accepted": True, "version": terms.get("version")})
