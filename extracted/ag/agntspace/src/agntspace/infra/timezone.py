"""Timezone utilities — single source of truth for local time conversion.

All internal timestamps remain UTC. This module provides helpers to convert
UTC → user's local timezone for display and schedule interpretation.

Resolution order (``_resolve_tz``):

1. Explicit config (``schedule.timezone``).
2. The system's timezone, via ``tzlocal`` — honours ``$TZ`` where set, and
   otherwise reads ``/etc/localtime`` (POSIX) or the registry's
   ``TimeZoneKeyName`` (Windows), mapping it to an IANA zone.
3. ``$TZ`` parsed directly — a safety net for installs where ``tzlocal`` is
   somehow absent.
4. UTC.

Step 2 is load-bearing and must not be dropped: until 2026-07-15 this
docstring promised it while ``_resolve_tz`` did not implement it, so every
install that had not hand-set ``timezone`` in config.toml silently ran on
**UTC** — Windows never sets ``$TZ``, so step 3 never fired there. The
symptom is subtle rather than loud: the app keeps working, but every local-day
boundary (budget resets, cron hours, daily memory filenames) sits at the wrong
hour, and ``config.py`` advertises ``timezone = ""`` as "auto-detect".
"""

from __future__ import annotations

import logging
import time
import tomllib
from datetime import UTC, date, datetime, tzinfo
from functools import lru_cache
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    _HAS_ZONEINFO = True
except ImportError:
    _HAS_ZONEINFO = False

log = logging.getLogger(__name__)

# ── Module-level configured timezone ──
# Set once at startup via ``configure(tz_name)`` from main.py.
# All helpers read from this; never mutated after startup except in tests.
_configured_tz: str = ""


def configure(tz_name: str) -> None:
    """Set the app-wide timezone.

    Called at boot from the lifespan (``main.py``), by the ``PUT
    /api/settings/timezone`` handler, and by the config hot-reload below when
    it observes a change another process wrote. Idempotent: reconfiguring to the
    current value is a no-op re-resolve.
    """
    global _configured_tz  # noqa: PLW0603
    _configured_tz = tz_name
    # Invalidate cached resolver
    _resolve_tz.cache_clear()


# ── Cross-process config hot-reload ───────────────────────────────────
# The resolved zone is a per-process module global, but web / worker /
# scheduler are three SEPARATE OS processes (see automation/multiplexer.py).
# A `PUT /api/settings/timezone` reaches only the web process — it persists
# config.toml and calls configure() in-process. Without the reload below, the
# worker and scheduler keep the OLD zone until they restart, so /api/health
# reports the new zone while daily briefing / EOD / reflection boundaries still
# fire on the old one. This mirrors ModelRouter.maybe_hot_reload(): every
# process re-reads the shared config file on its own next resolve, throttled so
# it's a stat(), not a parse, on the hot path.
#
# OPT-IN by design. enable_config_hot_reload() is called ONLY from the server
# lifespan. The CLI (short-lived, reads config once) and tests (which pin an
# explicit zone via configure()) never enable it — so a re-read can never
# clobber a test's or a one-shot command's explicit configure().
_hot_reload_path: Path | None = None
_config_mtime: float = 0.0
_last_reload_check: float = 0.0
# arch:deterministic — throttle for the config.toml mtime poll. 5 s balances
# "a timezone change propagates promptly across processes" against "don't stat
# a file on every get_tz()"; same value ModelRouter uses for the same reason.
_RELOAD_CHECK_TTL: float = 5.0


def enable_config_hot_reload(config_path: str | Path) -> None:
    """Arm cross-process timezone propagation from ``config_path``.

    Idempotent; call once from the server lifespan. Thread-safety: the globals
    it toggles are written without a lock, because the only race is two threads
    both re-reading and reconfiguring to the SAME value — an idempotent no-op
    (same reasoning ModelRouter.maybe_hot_reload relies on).
    """
    global _hot_reload_path  # noqa: PLW0603
    _hot_reload_path = Path(config_path)


def _maybe_reload_from_config() -> None:
    """Re-read ``[schedule] timezone`` if config.toml changed on disk (throttled).

    Never raises: a timezone read must never break the caller that only wanted
    the current zone. No file / unreadable / mid-write → leave the current
    zone in place.
    """
    global _last_reload_check, _config_mtime  # noqa: PLW0603
    path = _hot_reload_path
    if path is None:
        return
    now = time.monotonic()
    if now - _last_reload_check < _RELOAD_CHECK_TTL:
        return
    _last_reload_check = now
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return  # no config yet (pre-init) — the resolver's auto-detect stands
    if mtime == _config_mtime:
        return
    _config_mtime = mtime
    try:
        with open(path, "rb") as fh:
            data = tomllib.load(fh)
        new_tz = str(data.get("schedule", {}).get("timezone", "") or "")
    except Exception:  # noqa: BLE001 — a malformed/half-written file must not raise
        return
    if new_tz != _configured_tz:
        log.info(
            "Timezone hot-reload: '%s' -> '%s' (config.toml changed under another process)",
            _configured_tz or "(auto-detect)",
            new_tz or "(auto-detect)",
        )
        configure(new_tz)


@lru_cache(maxsize=1)
def _resolve_tz() -> tzinfo:
    """Resolve the effective timezone. Cached after first call."""

    def _try_zoneinfo(name: str) -> tzinfo | None:
        """Try to create a ZoneInfo; return None if tzdata is missing."""
        if not _HAS_ZONEINFO:
            return None
        try:
            return ZoneInfo(name)
        except Exception:
            return None

    def _try_system_tz() -> tzinfo | None:
        """Resolve the OS's own timezone. Returns None if it can't be read."""
        try:
            from tzlocal import get_localzone

            tz = get_localzone()
        except Exception:  # tzlocal absent, or no readable OS tz
            return None
        # tzlocal >=5 returns a zoneinfo.ZoneInfo. Guard the type anyway: a
        # non-tzinfo here would fail far away, inside astimezone().
        return tz if isinstance(tz, tzinfo) else None

    # 1. Explicit config
    if _configured_tz:
        tz = _try_zoneinfo(_configured_tz)
        if tz:
            return tz
        log.warning("Invalid timezone '%s' in config, falling back to auto-detect", _configured_tz)

    # 2. The system's timezone — the "auto-detect" config.py advertises.
    tz = _try_system_tz()
    if tz:
        return tz

    # 3. TZ env var (IANA name) — safety net if tzlocal is unavailable.
    import os
    tz_env = os.environ.get("TZ", "")
    if tz_env and "/" in tz_env:
        tz = _try_zoneinfo(tz_env)
        if tz:
            return tz

    # 4. UTC. Reached only when the OS tz is unreadable AND $TZ is unset —
    # a real fallback now, rather than the default path it used to be.
    log.warning(
        "Could not detect the system timezone; falling back to UTC. "
        "Set [schedule] timezone in config.toml to silence this."
    )
    tz = _try_zoneinfo("UTC")
    if tz:
        return tz

    # 5. Bare stdlib UTC fallback (no tzdata package installed)
    return UTC


def get_tz() -> tzinfo:
    """Return the effective user timezone.

    The single chokepoint every other helper routes through — so the config
    hot-reload lives here, gated on being armed (it is inert until the server
    lifespan calls enable_config_hot_reload()).
    """
    if _hot_reload_path is not None:
        _maybe_reload_from_config()
    return _resolve_tz()


def get_tz_name() -> str:
    """Return the IANA name of the effective timezone (e.g. 'Europe/Stockholm')."""
    tz = get_tz()
    name = str(tz)
    # timezone.utc stringifies to "UTC" which is fine, but ZoneInfo
    # stringifies as the IANA key. Both are acceptable.
    return name if name != "UTC+00:00" else "UTC"


def now_local() -> datetime:
    """Return the current time in the user's local timezone (tz-aware)."""
    return datetime.now(UTC).astimezone(get_tz())


def to_local(dt: datetime) -> datetime:
    """Convert a UTC (or any tz-aware) datetime to the user's local timezone.

    Naive datetimes are assumed to be UTC.
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(get_tz())


def local_today() -> str:
    """Return today's date string (YYYY-MM-DD) in the user's local timezone.

    This is the correct boundary for journal files, daily memory, etc.
    """
    return now_local().strftime("%Y-%m-%d")


def local_day_start_utc(day: date | None = None) -> datetime:
    """The UTC instant at which the given LOCAL calendar day began.

    This is the correct lower bound for "today" over a UTC-stored timestamp
    column. The tempting shortcut — ``f"{local_today()}T00:00:00"`` — is a
    bug: it pins LOCAL midnight's *date* to UTC midnight's *instant*, so the
    window silently starts at 02:00 local in Stockholm (and 19:00 the previous
    day in Los Angeles).

    Returns an aware UTC datetime; ``.isoformat()`` it to compare against
    columns written by ``datetime.now(UTC).isoformat()``. Render the bound the
    same way the stamp was rendered — a local-offset bound compared
    lexicographically against UTC-offset rows compares digits, not instants.
    """
    d = day or now_local().date()
    return datetime.combine(d, datetime.min.time(), tzinfo=get_tz()).astimezone(UTC)


def local_month_start_utc() -> datetime:
    """The UTC instant at which the current LOCAL calendar month began.

    Same contract as :func:`local_day_start_utc`, for monthly windows.
    """
    first = now_local().date().replace(day=1)
    return local_day_start_utc(first)


def local_hour() -> int:
    """Return the current hour (0-23) in the user's local timezone.

    Used by the daily cycle to decide morning/evening triggers.
    """
    return now_local().hour


def local_weekday() -> int:
    """Return the current weekday (0=Monday, 6=Sunday) in the user's local timezone."""
    return now_local().weekday()


def format_local(dt: datetime, fmt: str = "%Y-%m-%d %H:%M") -> str:
    """Format a datetime in the user's local timezone."""
    return to_local(dt).strftime(fmt)


def format_iso_local(dt: datetime) -> str:
    """Format a datetime as ISO 8601 with the local timezone offset.

    Example: '2026-04-17T09:30:00+02:00'
    """
    return to_local(dt).isoformat()
