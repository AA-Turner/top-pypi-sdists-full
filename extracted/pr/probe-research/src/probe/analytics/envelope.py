"""What every CLI event carries besides its own props: `os`, `arch`, `internal`, `test_team` and an install's
attempt stamp (install-audit C2, C9, C20; alerting audit D1). Why each: DESIGN.md (envelope.py)."""

from __future__ import annotations

import hashlib
import os
import platform
import sys
from collections.abc import Mapping

from probe.analytics import core
from probe.foundation import install_stamp

#: Set (to anything but an off word) on a test rig or a Probe developer's machine: its events say
#: `internal: true` (D13). The launcher reads the same name.
INTERNAL_ENV = "PROBE_TELEMETRY_INTERNAL"
#: CI providers' own markers: a runner is never a person.
CI_ENVS = ("CI", "GITHUB_ACTIONS", "GITLAB_CI", "BUILDKITE")
#: Account email domains of Probe's own people and its smoke users.
INTERNAL_DOMAINS = ("prbe.ai", "sandbox.test")
_OFF_WORDS = frozenset({"", "0", "false", "no", "off"})
#: Node's spelling of each machine (the launcher's `process.arch`), so CLI and launcher events break down alike.
_ARCH_NAMES = {"x86_64": "x64", "amd64": "x64", "aarch64": "arm64", "arm64": "arm64", "i386": "ia32",
               "i686": "ia32", "x86": "ia32"}

#: The event property, and the key the sign-in records it under in the context's `identity` (alerting audit D1):
#: the server's `GET /v1/me` says the signed-in team is one of Probe's own test teams.
TEST_TEAM_KEY = "test_team"
#: The event property, and the key a pinned computer identity carries it under (`TelemetryContext.pin_machine`).
INTERNAL_KEY = "internal"

#: The install stamp once read, keyed by the reader that answered it (`foundation.install_stamp`).
_install_read: tuple[object, dict[str, object]] | None = None


def get_os_name() -> str:
    """`darwin`, `linux` or `windows`: the launcher's `os` words."""
    return "windows" if sys.platform == "win32" else sys.platform


def get_arch() -> str:
    """`x64`, `arm64`, ...: Node's words for this machine."""
    machine = platform.machine().lower()
    return _ARCH_NAMES.get(machine, machine or "unknown")


def is_internal_env(env: Mapping[str, str] | None = None) -> bool:
    """Is this process a test rig, CI runner or Probe dev machine (`INTERNAL_ENV` or a CI marker)?"""
    values = os.environ if env is None else env
    return any((values.get(name) or "").strip().lower() not in _OFF_WORDS for name in (INTERNAL_ENV, *CI_ENVS))


def is_internal_email(email: object) -> bool:
    """Is `email` one of Probe's own people or smoke users (`INTERNAL_DOMAINS`)?"""
    if not isinstance(email, str) or "@" not in email:
        return False
    domain = email.rsplit("@", 1)[1].strip().lower()
    return any(domain == name or domain.endswith("." + name) for name in INTERNAL_DOMAINS)


def get_test_team_tag(token: str) -> str:
    """A one-way tag of the token a test-team sign-in was answered for: the record holds only for that token."""
    return hashlib.sha256(b"probe.analytics.test_team/1\0" + token.encode("utf-8", "backslashreplace")).hexdigest()[:16]


def get_test_team_record(who: object, token: str | None) -> dict[str, str]:
    """What a sign-in adds to the context's `identity` from its `GET /v1/me` answer: `{"test_team": <tag>}` for one
    of Probe's own test teams, else nothing (an older server's answer has no key: a real team)."""
    if not token or not isinstance(who, dict) or who.get(TEST_TEAM_KEY) is not True:
        return {}
    return {TEST_TEAM_KEY: get_test_team_tag(token)}


def is_test_team_login(config: Mapping[str, object] | None = None) -> bool:
    """Is the token events go out under (env over config, `core.effective_token`) one a sign-in recorded as a
    test team's? A newer login with no record of its own is a real team. False when anything is unreadable."""
    try:
        config = core.read_cli_config() if config is None else config
        identity = config.get("identity")
        token = core.effective_token(dict(config))
        if not isinstance(identity, dict) or not token:
            return False
        return identity.get(TEST_TEAM_KEY) == get_test_team_tag(token)
    except Exception:  # noqa: BLE001 -- telemetry never breaks its caller
        return False


def get_install_props() -> dict[str, object]:
    """The install stamp the CLI's reader answers (`foundation.install_stamp`), read once per process; empty with
    no reader, or when it fails."""
    global _install_read
    source = install_stamp.get_install_source()
    if source is None:
        return {}
    if _install_read is None or _install_read[0] is not source:
        try:
            props = {key: value for key, value in dict(source() or {}).items() if value is not None}
        except Exception:  # noqa: BLE001 -- telemetry never breaks its caller
            props = {}
        _install_read = (source, props)
    return _install_read[1]
