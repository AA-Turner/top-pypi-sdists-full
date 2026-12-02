"""This computer as a machine, driven from the app instead of a terminal (2026-11-18).

The hub side of joining has always been on the Agent runs page (create a code,
Nearby → Join). The machine side existed only as ``agntspace machine offer`` /
``join`` / ``leave`` in a terminal, so joining a Mac meant typing commands on
it. ``ThisMachine`` drives the same pieces from the server process that serves
the page:

- ``start_offer`` runs a ``MachineOffer`` (``machines/nearby.py``) in the
  background. A hub that asks to join shows up in ``state()["offer"]["requests"]``
  with the 6-digit code; nothing is shared until the person here calls
  ``decide(pairing_id, allow=True)`` after comparing the code.
- ``join_link`` redeems a join link pasted from the hub, exactly as
  ``agntspace machine join`` does.
- After a join the machine agent's autostart entry is installed, as the CLI
  does, so the machine keeps running jobs after the page is closed.
- ``leave`` removes the autostart entry and forgets the hub and the token.

One offer at a time per process; the routes live in the process that serves the
page, so the state they read is the state the offer writes.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from collections.abc import Callable
from typing import Any

from agntspace.machines.nearby import ALLOW_TIMEOUT_S, MachineOffer, PairingError, PendingPairing

log = logging.getLogger(__name__)

MAX_OFFER_MINUTES = 30  # arch:deterministic — same bound as `agntspace machine offer --minutes`


class ThisMachineError(Exception):
    """A request the page made cannot be done; ``code`` is stable for the page."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _version() -> str:
    try:
        from importlib.metadata import version

        return version("agntspace")
    except Exception:  # noqa: BLE001
        return ""


class ThisMachine:
    """The machine side of joining a hub, for one server process.

    ``record`` is called with (action, summary, details, importance) for every
    change the person makes or the offer completes, so the agent sees it
    (Rule 13). The dependencies are injectable for tests.
    """

    def __init__(
        self,
        *,
        record: Callable[[str, str, dict[str, Any], str], None] | None = None,
        offer_factory: Callable[..., MachineOffer] = MachineOffer,
        join_hub: Callable[..., Any] | None = None,
        join_hub_channel: Callable[..., Any] | None = None,
        install_service: Callable[[], str] | None = None,
        uninstall_service: Callable[[], str] | None = None,
        service_status: Callable[[], dict[str, Any]] | None = None,
        local_module: Any = None,
    ) -> None:
        if local_module is None:
            from agntspace.machines import local as local_module
        if join_hub is None:
            from agntspace.machines.joining import join_hub
        if join_hub_channel is None:
            from agntspace.machines.joining import join_hub_channel
        if install_service is None or uninstall_service is None or service_status is None:
            from agntspace.automation import daemon

            install_service = install_service or daemon.install_machine_service
            uninstall_service = uninstall_service or daemon.uninstall_machine_service
            service_status = service_status or daemon.machine_service_status
        self._record = record or (lambda *_args: None)
        self._offer_factory = offer_factory
        self._join_hub = join_hub
        self._join_hub_channel = join_hub_channel
        self._install_service = install_service
        self._uninstall_service = uninstall_service
        self._service_status = service_status
        self._local = local_module
        self._offer: MachineOffer | None = None
        self._task: asyncio.Task | None = None
        self._last: dict[str, Any] = {}

    # ── reading ────────────────────────────────────────────────────────
    async def state(self) -> dict[str, Any]:
        joined = self._local.load_state()
        hub: dict[str, Any] | None = None
        if joined is not None:
            try:
                svc = await asyncio.to_thread(self._service_status)
            except Exception:  # noqa: BLE001 — a status probe must not fail the page
                svc = {}
            hub = {
                "url": joined.hub_url,
                "name": joined.name,
                "joined_at": joined.joined_at,
                "agent_installed": bool(svc.get("installed")),
                "agent_running": bool(svc.get("running")),
            }
        return {
            "default_name": self._local.default_name(),
            "joined": hub,
            "offer": self._offer_state(),
            "last": dict(self._last),
        }

    def _offer_state(self) -> dict[str, Any] | None:
        offer = self._offer
        if offer is None or self._task is None or self._task.done():
            return None
        return {
            "name": offer.name,
            "ends_in": max(0, round(offer.ends_at - time.monotonic())),
            "paused": offer.paused,
            "requests": [
                {"pairing_id": p.pairing_id, "hub_name": p.hub_name, "hub_address": p.hub_address,
                 "code": f"{p.code[:3]} {p.code[3:]}"}
                for p in offer.pending.values()
                if not p.decided.is_set()
            ],
        }

    # ── offering ───────────────────────────────────────────────────────
    async def start_offer(self, *, name: str = "", minutes: int = 10) -> dict[str, Any]:
        if self._local.load_state() is not None:
            raise ThisMachineError(
                "already_joined",
                "This computer is already a machine of another AgntSpace. Leave that one first.",
            )
        if self._offer_state() is not None:
            return await self.state()
        minutes = max(1, min(MAX_OFFER_MINUTES, int(minutes)))
        machine_name = (name or "").strip() or self._local.default_name()
        offer = self._offer_factory(name=machine_name, decide=self._decide, join=self._join, seconds=minutes * 60,
                                    join_channel=self._join_channel)
        try:
            await offer.start()
        except OSError as exc:
            raise ThisMachineError(
                "offer_unavailable",
                f"This computer cannot offer itself right now ({exc}). Another offer may already be running here, "
                "for example `agntspace machine offer` in a terminal.",
            ) from None
        self._offer = offer
        self._last = {}
        self._task = asyncio.create_task(self._serve(offer))
        self._record(
            "machine_offer_started",
            f"User let another AgntSpace on this network join this computer as '{machine_name}' for {minutes} minutes",
            {"name": machine_name, "minutes": minutes},
            "medium",
        )
        return await self.state()

    async def stop_offer(self) -> dict[str, Any]:
        offer, task = self._offer, self._task
        if offer is not None:
            for pending in list(offer.pending.values()):
                pending.allowed = False
                pending.decided.set()
            await offer.stop()
        if task is not None and not task.done():
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task
        if offer is not None:
            self._last = {"outcome": "stopped"}
            self._record("machine_offer_stopped", "User stopped offering this computer", {}, "low")
        self._offer, self._task = None, None
        return await self.state()

    async def decide(self, pairing_id: str, *, allow: bool) -> dict[str, Any]:
        offer = self._offer
        pending = offer.pending.get(pairing_id) if offer is not None else None
        if pending is None or pending.decided.is_set():
            raise ThisMachineError(
                "no_request",
                "That request is no longer waiting. The other computer may have cancelled it, or it timed out.",
            )
        pending.allowed = allow
        pending.decided.set()
        self._record(
            "machine_join_allowed" if allow else "machine_join_denied",
            (f"User allowed {pending.hub_name} to use this computer as a machine (codes matched)" if allow
             else f"User refused {pending.hub_name}'s request to use this computer"),
            {"hub": pending.hub_name, "address": pending.hub_address},
            "high" if allow else "medium",
        )
        return await self.state()

    async def _decide(self, pending: PendingPairing) -> bool:
        """Wait for the person here: Allow or Deny on the page, or no answer in time."""
        try:
            await asyncio.wait_for(pending.decided.wait(), ALLOW_TIMEOUT_S)
        except TimeoutError:
            return False
        return pending.allowed

    async def _join(self, link: str) -> dict[str, Any]:
        from agntspace.machines.joining import JoinRefused

        name = self._offer.name if self._offer is not None else self._local.default_name()
        try:
            joined = await self._join_hub(link, name=name, version=_version())
        except JoinRefused as exc:
            raise PairingError(exc.code, str(exc)) from None
        return {"name": joined.machine.get("name") or name, "machine_id": joined.machine.get("id") or "",
                "hub": joined.hub_url}

    async def _join_channel(self, payload: dict[str, Any], hub_address: str) -> dict[str, Any]:
        """A Nearby join where the hub opens every connection to this computer."""
        from agntspace.machines.joining import JoinRefused

        offer = self._offer
        name = offer.name if offer is not None else self._local.default_name()
        install = offer.install if offer is not None else ""
        try:
            return await asyncio.to_thread(self._join_hub_channel, payload, name=name, install=install)
        except JoinRefused as exc:
            raise PairingError(exc.code, str(exc)) from None

    async def _serve(self, offer: MachineOffer) -> None:
        try:
            result = await offer.serve()
        except Exception as exc:  # noqa: BLE001 — the page reports it; nothing else may crash
            log.warning("machine offer failed", exc_info=True)
            self._last = {"outcome": "failed", "message": str(exc)}
            return
        if result:
            self._last = {"outcome": "joined", "hub": result.get("hub", ""), "name": result.get("name", ""),
                          "agent": await self._install()}
            self._record(
                "machine_joined_hub",
                f"This computer joined {result.get('hub', '')} as machine '{result.get('name', '')}'",
                {"hub": result.get("hub", ""), "name": result.get("name", "")},
                "high",
            )
        elif offer.paused:
            self._last = {"outcome": "paused", "message": "Stopped offering after repeated refused requests."}
        else:
            self._last = {"outcome": "expired"}

    async def _install(self) -> str:
        try:
            return await asyncio.to_thread(self._install_service)
        except Exception as exc:  # noqa: BLE001
            log.warning("machine agent autostart install failed", exc_info=True)
            return f"The autostart entry could not be installed: {exc}"

    # ── joining with a link, leaving ───────────────────────────────────
    def joined(self) -> bool:
        return self._local.load_state() is not None

    def joined_hub(self) -> tuple[str, str] | None:
        """The hub this computer joined and its machine token, or None."""
        state = self._local.load_state()
        if state is None:
            return None
        load_token = getattr(self._local, "load_token", None)
        return str(state.hub_url), (str(load_token() or "") if callable(load_token) else "")

    async def join_link(self, link: str, *, name: str = "", own_hub: bool = False) -> dict[str, Any]:
        """Join the hub a link names. ``own_hub`` is the one-click path: the
        hub is the AgntSpace serving this page and the link was built here,
        over loopback, so no code is shown or copied."""
        from agntspace.machines.agent import InsecureHub
        from agntspace.machines.joining import JoinRefused

        if self._local.load_state() is not None:
            raise ThisMachineError(
                "already_joined",
                "This computer is already a machine of another AgntSpace. Leave that one first.",
            )
        link = (link or "").strip()
        if not link:
            raise ThisMachineError("no_link", "Paste the join link the other computer shows.")
        machine_name = (name or "").strip() or self._local.default_name()
        try:
            joined = await self._join_hub(link, name=machine_name, version=_version())
        except InsecureHub as exc:
            raise ThisMachineError("insecure_hub", f"{exc} The code is still unused.") from None
        except JoinRefused as exc:
            raise ThisMachineError(exc.code, str(exc)) from None
        agent = await self._install()
        self._last = {"outcome": "joined", "hub": joined.hub_url,
                      "name": joined.machine.get("name") or machine_name, "agent": agent}
        if own_hub:
            self._record(
                "machine_joined_own_hub",
                f"User made this computer a machine of its own AgntSpace as '{self._last['name']}'",
                {"hub": joined.hub_url, "name": self._last["name"]},
                "high",
            )
        else:
            self._record(
                "machine_joined_hub",
                f"This computer joined {joined.hub_url} as machine '{self._last['name']}' with a join link",
                {"hub": joined.hub_url, "name": self._last["name"]},
                "high",
            )
        return await self.state()

    async def leave(self) -> dict[str, Any]:
        joined = self._local.load_state()
        if joined is None:
            raise ThisMachineError("not_joined", "This computer is not a machine of another AgntSpace.")
        try:
            message = await asyncio.to_thread(self._uninstall_service)
        except Exception as exc:  # noqa: BLE001
            message = f"The autostart entry could not be removed: {exc}"
        self._local.clear_token()
        self._local.clear_state()
        self._last = {"outcome": "left", "hub": joined.hub_url, "agent": message}
        self._record(
            "machine_left_hub",
            f"User made this computer leave {joined.hub_url}",
            {"hub": joined.hub_url},
            "high",
        )
        return await self.state()
