"""Redeem a machine join link: the one path behind ``agntspace machine join``
and the nearby (one-click) join.

The hub's certificate authority is checked against the fingerprint the link
carries and stored, so every later connection is pinned to it; the token must
have the ``machine`` scope; it is stored encrypted; the machine says hello.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from agntspace.machines import local
from agntspace.machines.agent import MachineAgent, check_hub_transport
from agntspace.security.pairing_client import PairRefused, pair_with_node
from agntspace.security.pairing_devices import parse_pair_link


class JoinRefused(Exception):
    """Joining stopped before anything was stored (or, for ``wrong_scope``, nothing kept)."""

    def __init__(self, code: str, message: str, detail: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.detail = detail or {}


@dataclass
class Joined:
    hub_url: str
    name: str
    machine: dict[str, Any]
    hello_error: str = ""


async def join_hub(link_or_code: str, *, name: str, version: str, node: str = "", fingerprint: str = "") -> Joined:
    try:
        hub_address = node.strip() or parse_pair_link(link_or_code).address
    except ValueError:
        hub_address = node.strip()
    if hub_address:
        # A machine takes jobs from a hub on another computer over HTTPS only.
        check_hub_transport(hub_address)
    try:
        outcome = await pair_with_node(link_or_code, node=node.strip() or None, fingerprint=fingerprint.strip() or None,
                                       label=name, device_kind="machine")
    except PairRefused as exc:
        raise JoinRefused(exc.code, str(exc), exc.detail) from None
    if outcome.scope != "machine":
        raise JoinRefused(
            "wrong_scope",
            f"That code is a '{outcome.scope}' device code, not a machine code. Nothing was stored. Revoke the token "
            f"named '{outcome.label}' on the hub (Settings → Security → Remote access).",
        )
    local.save_token(outcome.token)
    local.save_state(local.MachineState(hub_url=outcome.url, name=name, token_id=outcome.token_id, ca_pem=outcome.ca_pem,
                                        joined_at=datetime.now(UTC).isoformat(timespec="seconds")))
    agent = MachineAgent(hub_url=outcome.url, token=outcome.token, info=local.machine_info(name, version),
                         work_dir=local.work_dir(), runners_dir=local.runners_dir(), ca_pem=outcome.ca_pem)
    try:
        async with agent._client_factory() as client:  # noqa: SLF001
            machine = await agent.hello(client)
        return Joined(outcome.url, name, machine)
    except Exception as exc:  # noqa: BLE001
        return Joined(outcome.url, name, {}, hello_error=str(exc))


def join_hub_channel(payload: dict[str, Any], *, name: str, install: str, port: int | None = None) -> dict[str, Any]:
    """Join from a channel hand-over (Nearby): the hub opens every connection.

    ``payload`` arrived sealed by the code both people compared: the machine
    token, the hub's channel certificate and the hub's address (shown, never
    dialled). Nothing is fetched from the hub, because on a Mac whose Python
    has no code signature this computer may not open a connection to it
    (tasks/plan-machine-hub-dials.md). The machine's own channel certificate
    is made (or reused) here and returned for the hub to pin.
    """
    from agntspace.machines import channel

    token = str(payload.get("token") or "")
    hub_cert = str(payload.get("hub_cert") or "")
    if not token or "BEGIN CERTIFICATE" not in hub_cert:
        raise JoinRefused("bad_message", "The hub's hand-over was incomplete. Nothing was stored.")
    try:
        channel.fingerprint(hub_cert)
    except ValueError:
        raise JoinRefused("bad_message", "The hub's certificate could not be read. Nothing was stored.") from None
    hub_url = str(payload.get("hub_url") or "")
    ident = channel.machine_identity(name)
    chosen = int(port or channel.DEFAULT_PORT)
    local.save_token(token)
    local.save_state(local.MachineState(hub_url=hub_url, name=name, joined_at=datetime.now(UTC).isoformat(timespec="seconds"),
                                        transport="channel", hub_cert=hub_cert, channel_port=chosen, install=install))
    return {"name": name, "machine_id": "", "hub": hub_url or str(payload.get("hub_name") or ""),
            "channel_cert": ident.cert_pem, "channel_port": chosen, "install": install}
