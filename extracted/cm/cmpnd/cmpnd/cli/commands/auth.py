"""Auth commands: who the key belongs to, and the caller's notification settings."""

from __future__ import annotations

import argparse
import urllib.parse
from argparse import ArgumentParser, _SubParsersAction
from typing import Any

from .. import api_client, credentials

_NOTIFICATION_SETTINGS = "/api/v1/auth/notification-settings"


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
