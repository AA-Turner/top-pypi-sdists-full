"""Probe CLI telemetry: the install and import funnels, emitted in-process, fail-silent.

Events, funnel semantics, the contract (metadata only, async, gates): DESIGN.md (analytics.py).
"""

from __future__ import annotations
import contextlib
import logging
import os
import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import datetime, timezone
from probe.analytics import core as core
from probe.analytics import envelope
from probe.foundation.tls.tls import ssl_context
from probe.analytics.generated import ProductSurface
from probe.analytics.outcomes import IdentityMode, InvokedBy, Via
from probe.analytics import sender  # call through the module: one binding for tests to patch
from probe.generated.transcript_switch import SwitchedBy
#: Every wire value `surface` may carry (S5): anything else is left off the event.
_SURFACES = frozenset(member.value for member in ProductSurface)
#: Surfaces `emit` refused this process, so each is logged once.
_refused_surfaces: set[str] = set()
_logger = logging.getLogger(__name__)
#: Who asked for a Probe service action (`SwitchedBy`'s word), set on its child (plan R30).
ASKED_BY_ENV = "PROBE_ASKED_BY"


def is_person_asking() -> bool:
    """Did a person at a terminal ask for the Probe service action this process runs?"""
    return os.environ.get(ASKED_BY_ENV) == SwitchedBy.PERSON.value


def is_agent_asking() -> bool:
    """Did a program with no terminal (an agent's shell, a script) ask for the Probe service action
    this process runs? Nobody is there to approve anything in a browser."""
    return os.environ.get(ASKED_BY_ENV) == SwitchedBy.AGENT.value


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


@dataclass
class TelemetryContext:
    """The session handle threaded through the wizard and backfill.

    Disabled, emit() is a no-op, so call sites never branch; `telemetry=None`
    parameters normalize through :func:`null_context`.
    """

    session_id: str
    via: str  # Via value
    invoked_by: str  # InvokedBy value (tty-based; robots are non-tty)
    enabled: bool = True
    #: Identity resolved AHEAD of the one flow that destroys its credential
    #: (:meth:`pin_identity`); None for every other event.
    pinned_identity: dict | None = None
    #: The program this context's events came through (a `ProductSurface` value): written on
    #: every event last, so a payload `surface` never replaces it. None only on a null context.
    surface: str | None = None
    #: What this context's events carry under the payload and the process stamp: a detached import job's
    #: install attempt, replayed off its record (`job_context`, install-audit C2/O11).
    origin_props: dict = field(default_factory=dict)

    @classmethod
    def start(
        cls, *, via: str, interactive: bool, base_url: str | None, surface: ProductSurface
    ) -> "TelemetryContext":
        # Killswitch + hosted gate, once per context, before the sender thread exists. Accepted: a
        # mid-session switch to self-host emits until exit (the per-batch gate guards identity).
        try:
            is_enabled = not core.telemetry_disabled() and core.hosted_base_url(base_url)
        except Exception:
            is_enabled = False
        # A terminal's action run by the Probe service keeps its asker, under `via: service`
        # (plan T26): the install funnel does not split between the two paths.
        for_terminal = (via in (Via.WIZARD, Via.COMMAND)
                        and os.environ.get(ASKED_BY_ENV) in (SwitchedBy.PERSON.value, SwitchedBy.AGENT.value))
        person = is_person_asking()
        context = cls(
            session_id=uuid.uuid4().hex,
            via=Via.SERVICE if for_terminal else via,
            invoked_by=InvokedBy.HUMAN if interactive or person else InvokedBy.AUTOMATION,
            enabled=is_enabled,
            surface=str(surface),
        )
        if is_enabled:
            try:
                sender._ensure_sender()
            except Exception:
                context.enabled = False
        global _current
        _current = context
        return context

    def emit(
        self,
        event: str,
        *,
        identity_mode: str | None = None,
        on_sent: Callable[[], None] | None = None,
        may_send: Callable[[], bool] | None = None,
        event_uuid: str | None = None,
        timestamp: str | None = None,
        **props,
    ) -> None:
        """Stamp emit-time truth and enqueue; returns in microseconds.

        identity_mode defaults to the config's token presence AT EMIT TIME, so a
        forgotten kwarg never mislabels an authenticated event. Pass it only to pin
        a mode the caller knows better than the config. `on_sent` runs on the
        sender's thread once the batch holding it was taken (`sender.ON_SENT`);
        `may_send` there right before it goes (`sender.MAY_SEND`);
        `event_uuid` is the entry's own `uuid` (a resend counts once; PostHog also
        compares the day of its `timestamp`, so a record about a past day passes its own).
        """
        if not self.enabled:
            return
        try:
            if self.pinned_identity is not None and not identity_mode:
                # The config this would otherwise read is gone; the pin IS the
                # emit-time truth for these events.
                mode = IdentityMode.AUTHENTICATED
            else:
                mode = str(identity_mode) if identity_mode else identity_mode_from_config()
            properties = {
                "session_id": self.session_id,
                "via": self.via,
                "invoked_by": self.invoked_by,
                "identity_mode": mode,
            }
            properties.update({k: v for k, v in props.items() if v is not None and k != "surface"})
            for key, value in tuple(_stamp.items()):  # a snapshot: `hold_stamp` may end on another thread
                properties.setdefault(key, value)  # the payload's own value wins
            for key, value in (*self.origin_props.items(), *envelope.get_install_props().items()):
                properties.setdefault(key, value)  # a job's own attempt over this process's (O11)
            # Same contract as core.build_batch: detected or absent, never a
            # placeholder that reads as Claude Code for a Codex or pi user.
            detected = core.detect_agent_label()
            if detected is not None:
                properties.setdefault("agent", detected)
            # Last, and the context's own: the program is the context's to say, not a payload's (S5).
            if _is_known_surface(self.surface):
                properties["surface"] = self.surface
            record = {
                "event": event,
                "identity_mode": mode,
                "timestamp": timestamp or _now_iso(),
                "properties": properties,
            }
            if self.pinned_identity is not None:
                record["identity"] = self.pinned_identity
            if on_sent is not None:
                record[sender.ON_SENT] = on_sent
            if may_send is not None:
                record[sender.MAY_SEND] = may_send
            if event_uuid is not None:
                record["uuid"] = event_uuid
            sender._ensure_sender().put(record)
        except Exception:
            pass  # observability must never become observable


    def pin_identity(self) -> None:
        """Resolve this device's identity NOW, while its credential is present and valid.

        Uninstall's `finish_removal` revokes and clears the token before its event is
        sent, so send-time resolution would key it to `machine:<id>`, and every
        #probe-usage destination (filters on `email is_set`) would drop it. Usually a
        cache read; fail-soft (no pin, never a failed uninstall). Why: DESIGN.md (pin_identity).
        """
        if not self.enabled:
            return
        try:
            config = core.read_cli_config()
            identity = core.resolve_identity(config, machine=core.machine_id(), context=ssl_context())
            if identity.get("authenticated"):
                # The test-team verdict too, from the same sign-in: sign-out clears what it is read from.
                self.pinned_identity = {**identity, envelope.TEST_TEAM_KEY: envelope.is_test_team_login(config)}
        except Exception:
            pass  # observability must never become observable

    def pin_machine(self) -> None:
        """This context's events are the computer's, not a person's or a team's: a record kept for days would
        else be credited to whoever is signed in when it goes. Pass `identity_mode=ANONYMOUS` with it. Only the
        yes/no marks `internal` and `test_team` follow the sign-in, so Probe's own computers stay out of the numbers."""
        machine = core.machine_id()
        who = core.resolve_identity(core.read_cli_config(), machine=machine, context=ssl_context())
        self.pinned_identity = {
            "distinct_id": f"machine:{machine}", "customer_id": None, "workspace_id": None, "authenticated": False,
            envelope.INTERNAL_KEY: envelope.is_internal_email(who.get("email")),
        }


def _is_known_surface(surface: str | None) -> bool:
    """Is `surface` one of the closed list's values? An unknown one is logged once per process and
    left off the event, which still goes: analytics never breaks a command."""
    if surface in _SURFACES:
        return True
    if surface is not None and surface not in _refused_surfaces:
        _refused_surfaces.add(surface)
        # INFO, not WARNING: with no logging set up a WARNING prints on the person's terminal.
        _logger.info("telemetry: surface %r is not a ProductSurface; sent without one", surface)
    return False


def null_context() -> TelemetryContext:
    return TelemetryContext(
        session_id="", via=Via.NONE, invoked_by=InvokedBy.AUTOMATION, enabled=False
    )


#: What every event this process sends carries while `hold_stamp` holds it (an agent's install: PR24).
_stamp: dict[str, object] = {}


@contextlib.contextmanager
def hold_stamp(**props) -> Iterator[None]:
    """Stamp every event this process sends inside the block with `props` (None values left out); the
    stamp held before comes back after. Process-wide, as `_current` is: the wizard's own contexts carry it."""
    previous = dict(_stamp)
    add_stamp(**props)
    try:
        yield
    finally:
        _stamp.clear()
        _stamp.update(previous)


def get_stamp() -> dict[str, object]:
    """A copy of what `hold_stamp`/`add_stamp` hold now."""
    return dict(_stamp)


def add_stamp(**props) -> None:
    """Add to the stamp `hold_stamp` holds, for facts known only partway through (None values left out)."""
    _stamp.update({key: value for key, value in props.items() if value is not None})


#: The context this PROCESS started (one per command: a process constant). Its one job:
#: stamp the approving session onto a durable import record. Why not a parameter: DESIGN.md.
_current: TelemetryContext | None = None


def current() -> TelemetryContext:
    """This process's context, or a disabled one. Never None, never raises."""
    return _current if _current is not None else null_context()


def has_context() -> bool:
    """Did this process start a context (`TelemetryContext.start`)? A new one would take over its events."""
    return _current is not None


def track(event: str, **props) -> None:
    """Send one product event (an `Event` member or its EVENT_* name) under this
    process's ambient context: the one entry, callable from anywhere. A process that
    started no context sends nothing. Never raises."""
    current().emit(str(event), **props)  # str(member) is its wire name, on 3.10 too


def identity_mode_from_config() -> str:
    """anonymous|authenticated from token presence (env or config); no network.
    A PROBE_TOKEN env counts: it is authenticated everywhere else in the client."""
    try:
        if core.effective_token(core.read_cli_config()):
            return IdentityMode.AUTHENTICATED
    except Exception:
        pass
    return IdentityMode.ANONYMOUS
