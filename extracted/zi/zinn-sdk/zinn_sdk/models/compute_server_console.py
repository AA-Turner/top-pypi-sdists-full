from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.compute_server_console_kind import ComputeServerConsoleKind

T = TypeVar("T", bound="ComputeServerConsole")


@_attrs_define
class ComputeServerConsole:
    """A short-lived out-of-band console onto a machine.

    ⭐⭐ **Its whole value is that it works when SSH does not** — a bad firewall rule, a broken `sshd` config, a full
    disk, a kernel that will not boot. It is what turns "my server is unreachable, open a ticket" into something a
    customer fixes themselves.

    ⛔⛔ **Everything here is a credential.** The URL embeds a token that reaches the machine's console as if sitting at
    its keyboard. It is minted per request, returned once, never stored and never logged.

        Attributes:
            url (str): The console address, for `kind: url` (a page a browser opens) and `kind: wss` (a WebSocket endpoint a
                VNC client connects to). ⛔ **Blank on a `vnc` console, and that is not a failure** — that range publishes no
                address at all.

                ⛔⛔ **A `wss` console on a Zinn® Private Cloud machine is OUR address**
                (`wss://api.zinndigital.com/console/ws?ticket=…`, W43-49) and the ticket in it is **single-use** and lives five
                minutes. Open the console again for a second connection rather than reusing one — and treat the address as a
                credential, because it is one.
            password (str): The password the console asks for, when the provider issues one alongside the URL. `""` when the
                URL alone authenticates.
            expires_at (str): When it stops working, ISO-8601, or `""` when the provider does not say. ⛔ Blank does **not**
                mean "never" — these last minutes by design. A `url` and a `wss` console are both one-shot and expire; a `vnc`
                allow-list entry persists until it is cleared.
            kind (ComputeServerConsoleKind): ⛔⛔ **THREE genuinely different consoles, not three spellings of one, and `wss`
                was missing** (W22-B, D10906). `url` is a page a browser opens. `wss` is a one-shot WebSocket endpoint for a VNC
                client — our own cloud returns one, it was classified `url`, and `window.open` on it produced a blank tab; there
                is no `https` twin to fall back on (the same URL over `https` answers 503, measured). `vnc` is a display, a
                password and an IP allow-list with **no address at all**, because that range expects a native client pointed at
                the machine.
                ⛔ A client must test each member POSITIVELY. Branching `=== "url"` / `else` is what put a Launch button in front
                of a WebSocket endpoint, and it is how the next member added here would break the same screen again.
            host (str): The VNC host, for `kind: vnc`. ⛔ **May be blank, and that is a refusal rather than a gap**: where
                the only hostname a supplier states is its own branded one, we do not pass it on.
            port (int): The VNC port, `0` when the provider does not state one.
            allowed_ips (list[str]): The addresses currently permitted to reach the console. ⛔⛔ **An empty list on an IP-
                restricted console means NOBODY may connect** — the exact opposite of the "no restriction" an empty list usually
                implies. Read `ip_restricted`; never infer from the length.
            ip_restricted (bool): Whether the caller's address must be allow-listed before anything can connect. `false`
                means the credential alone is enough.
    """

    url: str
    password: str
    expires_at: str
    kind: ComputeServerConsoleKind
    host: str
    port: int
    allowed_ips: list[str]
    ip_restricted: bool

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        password = self.password

        expires_at = self.expires_at

        kind = self.kind.value

        host = self.host

        port = self.port

        allowed_ips = self.allowed_ips

        ip_restricted = self.ip_restricted

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "url": url,
                "password": password,
                "expires_at": expires_at,
                "kind": kind,
                "host": host,
                "port": port,
                "allowed_ips": allowed_ips,
                "ip_restricted": ip_restricted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        password = d.pop("password")

        expires_at = d.pop("expires_at")

        kind = ComputeServerConsoleKind(d.pop("kind"))

        host = d.pop("host")

        port = d.pop("port")

        allowed_ips = cast(list[str], d.pop("allowed_ips"))

        ip_restricted = d.pop("ip_restricted")

        compute_server_console = cls(
            url=url,
            password=password,
            expires_at=expires_at,
            kind=kind,
            host=host,
            port=port,
            allowed_ips=allowed_ips,
            ip_restricted=ip_restricted,
        )

        return compute_server_console
