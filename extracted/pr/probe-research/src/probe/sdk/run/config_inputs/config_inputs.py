"""`probe.init(config_inputs={...})`: the config lines the training code names as the run's inputs, linked
once when the run starts (`/uses`, provenance `declared`) on a background thread; what did not link goes
in the launch block as `inputs_unresolved`. Never raises into the script. Plan run-config-inputs D1, D2."""

from __future__ import annotations

import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from ...catalog.vocab import Role
from ...keep_secrets import get_keep_reason
from ..launch.fields import get_launch_fields
from .paths import MatchedValue, get_value_at, match_path
from .reasons import UnresolvedReason
from .values import to_use_target

#: Paths one run may name, and values it may link (the rest are `over_limit`).
MAX_ENTRIES = 32
MAX_VALUES = 64
#: A declared path's length on the wire (`UseIn.declared_path`); a value's in the launch block.
MAX_PATH_CHARS = 512
MAX_VALUE_CHARS = 512
#: Launch-block keys (T1/T4 wire contract).
CONFIG_INPUTS_KEY = "config_inputs"
UNRESOLVED_KEY = "inputs_unresolved"
#: The server's refusal code for a new source in a restricted project.
RESTRICTED_PROJECT_CODE = "restricted_project"


@dataclass
class ConfigInputs:
    """The checked `{path: role}` list, and the entries refused while checking it (launch errors)."""

    entries: dict[str, str] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    over_limit: list[str] = field(default_factory=list)

    @classmethod
    def from_mapping(cls, mapping: Any) -> "ConfigInputs":
        """Check what the caller passed. A bad entry is a launch error, never a raise."""
        out = cls()
        if mapping is None:
            return out
        if not isinstance(mapping, Mapping):
            out.errors.append(f"config_inputs: expected a {{path: role}} dict, got {type(mapping).__name__}")
            return out
        for path, role in mapping.items():
            if not isinstance(path, str) or not path.strip() or len(path) > MAX_PATH_CHARS:
                out.errors.append(f"config_inputs: {str(path)[:80]!r} is not a dotted config path")
                continue
            try:
                checked_role = Role(str(role).strip().lower()).value
            except ValueError:
                roles = ", ".join(r.value for r in Role)
                out.errors.append(f"config_inputs: {path}: {role!r} is not a role (one of {roles})")
                continue
            if len(out.entries) >= MAX_ENTRIES:
                out.over_limit.append(path.strip())
                continue
            out.entries[path.strip()] = checked_role
        return out


@dataclass(frozen=True)
class _Planned:
    matched: MatchedValue
    role: str


def to_unresolved(
    path: str, value: str | None, reason: UnresolvedReason, *, is_kept: bool = False
) -> dict[str, Any]:
    """One `inputs_unresolved` entry; the value cut, and scrubbed (never a credential) unless the run keeps its text."""
    shown = value[:MAX_VALUE_CHARS] if value is not None and is_kept else None
    if value is not None and not is_kept:
        from ...catalog.uri_credentials import find_uri_credential
        from ...redaction import scrub_string

        try:
            shown = scrub_string(value)
        except Exception:  # noqa: BLE001 -- an unscrubbable value is not shown
            shown = "<redacted>"
        if find_uri_credential(shown) is not None:
            shown = "<redacted>"
        shown = shown[:MAX_VALUE_CHARS]
    return {"path": path, "value": shown, "reason": reason.value}


def plan_links(
    inputs: ConfigInputs, config: Any, *, is_kept: bool = False
) -> tuple[list[_Planned], list[dict[str, Any]]]:
    """What to send, in order, and what is unresolved before anything is sent (no match, not a string,
    a value the redaction hides, over a limit). ``is_kept``: the run keeps its text, so nothing is hidden."""
    planned: list[_Planned] = []
    unresolved = [to_unresolved(path, None, UnresolvedReason.OVER_LIMIT) for path in inputs.over_limit]
    clean = config if is_kept else _scrub(config)
    for path, role in inputs.entries.items():
        found = match_path(config, path)
        if not found:
            unresolved.append(to_unresolved(path, None, UnresolvedReason.NO_MATCH))
        for matched in found:
            hidden = get_value_at(clean, matched.path)
            if not matched.is_text:
                shown = matched.value if isinstance(matched.value, str) else None
                unresolved.append(to_unresolved(matched.path, shown, UnresolvedReason.BAD_VALUE, is_kept=is_kept))
            elif hidden != matched.value:
                # The value scrub hides it (a credential key, a token inside the string): `runs.config`
                # never holds it, so it is never sent; shown as the scrub left it.
                shown = hidden if isinstance(hidden, str) else None
                unresolved.append(to_unresolved(matched.path, shown, UnresolvedReason.CREDENTIAL))
            elif len(planned) >= MAX_VALUES:
                unresolved.append(to_unresolved(matched.path, matched.value, UnresolvedReason.OVER_LIMIT, is_kept=is_kept))
            else:
                planned.append(_Planned(MatchedValue(matched.path, matched.value.strip()), role))
    return planned, unresolved


def _scrub(config: Any) -> Any:
    """``config`` as the SDK redaction leaves it (what `runs.config` holds); None, so that every value
    reads as hidden, when the scrub fails."""
    from ...redaction import default_scrub

    try:
        return default_scrub(config)
    except Exception:  # noqa: BLE001 -- unscrubbable: nothing is sent
        return None


def get_reason(result: Any) -> UnresolvedReason | None:
    """Why one `record_use` did not link, or None when it linked or was queued."""
    if result.is_unsent_moving:
        return UnresolvedReason.OFFLINE_MOVING
    error = result.error
    if error is None:
        return None
    message = getattr(error, "server_message", None)
    detail = getattr(error, "detail", None)
    codes = {
        getattr(message, "code", None),
        getattr(error, "reason", None),
        detail.get("code") if isinstance(detail, Mapping) else None,
    }
    if RESTRICTED_PROJECT_CODE in codes:
        return UnresolvedReason.RESTRICTED_PROJECT
    if getattr(error, "status", None) == 422 and "credential" in str(error):
        return UnresolvedReason.CREDENTIAL
    return UnresolvedReason.REFUSED


class ConfigInputsSender:
    """Links one run's config inputs on its own thread, then records what did not link."""

    def __init__(self, run: Any, inputs: ConfigInputs, config: Any) -> None:
        self._run = run
        self._inputs = inputs
        self._config = config
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.unresolved: list[dict[str, Any]] = []

    def start(self) -> None:
        """Send on a daemon thread; `init` does not wait. The run's close settles it (`settle`)."""
        self._thread = threading.Thread(target=self._send_all, name="probe-config-inputs", daemon=True)
        self._thread.start()

    def settle(self, until: float) -> None:
        """At the close: the sends get the first half of the time left; then what is still unsent is
        recorded `refused`, and the record gets the rest, until ``until``."""
        thread = self._thread
        if thread is None:
            return
        thread.join(max(0.0, 0.5 * (until - time.monotonic())))
        self._stop.set()
        thread.join(max(0.0, until - time.monotonic()))

    def _send_all(self) -> None:
        from ...catalog.catalog import DECLARED, record_use
        from ....foundation.safe_warn import safe_warn

        is_kept = get_keep_reason(self._run.id) is not None
        try:
            planned, unresolved = plan_links(self._inputs, self._config, is_kept=is_kept)
            for item in planned:
                path, value = item.matched.path, item.matched.value
                if self._stop.is_set():
                    unresolved.append(to_unresolved(path, value, UnresolvedReason.REFUSED, is_kept=is_kept))
                    continue
                target = to_use_target(value, is_kept=is_kept)
                if target.reason is not None:
                    unresolved.append(to_unresolved(path, value, target.reason, is_kept=is_kept))
                    continue
                result = record_use(
                    self._run, target.target, role=item.role, provenance=DECLARED, declared_path=path
                )
                reason = get_reason(result)
                if reason is not None:
                    unresolved.append(to_unresolved(path, value, reason, is_kept=is_kept))
            self.unresolved = unresolved
            get_launch_fields(self._run).add(
                self._run,
                {CONFIG_INPUTS_KEY: dict(self._inputs.entries), UNRESOLVED_KEY: unresolved},
                self._inputs.errors,
            )
            if unresolved:
                named = ", ".join(f"{u['path']} ({u['reason']})" for u in unresolved[:5])
                more = f" and {len(unresolved) - 5} more" if len(unresolved) > 5 else ""
                safe_warn.warn(
                    f"probe: {len(unresolved)} config input(s) did not link: {named}{more}; "
                    f"`probe run check {self._run.id}` lists them"
                )
        except Exception:  # noqa: BLE001 -- never into the job
            pass


def start_config_inputs(run: Any, mapping: Any, config: Any) -> ConfigInputsSender | None:
    """Check ``mapping`` and start linking its values from ``config`` (the run's effective config).
    Kept on the run as `_config_inputs_sender` for its close. None when there is nothing to do."""
    inputs = ConfigInputs.from_mapping(mapping)
    if not inputs.entries and not inputs.errors and not inputs.over_limit:
        return None
    sender = ConfigInputsSender(run, inputs, config or {})
    run.__dict__["_config_inputs_sender"] = sender
    sender.start()
    return sender
