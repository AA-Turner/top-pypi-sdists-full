"""Which gated skills this person may see (`GET /v1/me/gated-skills`, A24), kept on disk for the session-start
skill sync (`root_skills_core.load_allowed_gated`): at sign-in, and on the daemon's message poll at most hourly.

Each kept answer also brings every agent's gated copies in line at once (`apply_gated_copies`): Codex lists its
skills when a session starts, BEFORE its SessionStart hook runs, so a copy only that hook makes reaches the session
after next (the compute-tests T3 eval: Codex never saw compute-setup); and Claude Code's copy came only with its
plugin's session-start sync, so a person who signed in during a chat (or has no plugin yet) never got it (T4b).

EVERY AGENT PROBE SETS UP takes them (`CAPABILITY_GATED_SKILLS`), each in its own home's `skills/`: Claude Code,
Codex, pi, Kimi Code, Cursor and Antigravity. The server keys each skill to its FEATURE's flag, so turning a feature on for a
person reaches all their agents by the next kept answer. No skill is gated today (`compute-setup` left the set, 11-27).
Where each agent loads skills from, and when it sees a new one: `DESIGN.md` ("Gated skills")."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Protocol

from probe.foundation.skills import root_skills_core as core
from probe.generated.api_paths import ME_GATED_SKILLS

GATED_SKILLS_PATH = ME_GATED_SKILLS
#: One try, this long at most: a sign-in or a poll never waits longer on it.
FETCH_TIMEOUT_S = 5.0
#: A kept answer younger than this is not asked again (well inside `core.GATED_FRESH_S`).
REFRESH_S = 3600.0
#: After a failed ask, this process waits this long before the next (`refresh_if_due`).
RETRY_AFTER_FAILURE_S = 600.0


class KeyHeaders(Protocol):
    """A key and the headers every request made with it sends (`probe.sdk.settings.machine_key.LimitedKey`): the
    caller builds it, so this foundation module never reaches up into the SDK for the machine id (F1 D21)."""

    def get_auth_headers(self) -> "dict[str, str]": ...
#: Answers that mean "no gated skill" for sure: a refused key, or a server without the route.
_DENIED_STATUSES = (401, 403, 404)

_next_try_at = 0.0

#: Under `~/.local/state/probe/`, beside the kept answer: `{"agents": [<harness id>, ...]}`, the agents Probe was
#: taken out of (`mark_taken_out`). The device stays signed in after one agent's uninstall, so without this the next
#: kept answer would copy the gated skill straight back into an agent that no longer has Probe.
TAKEN_OUT_NAME = "gated-skills-taken-out.json"


def _get_taken_out_path() -> Path:
    return core.get_gated_cache_path().with_name(TAKEN_OUT_NAME)


def load_taken_out() -> frozenset:
    """The agents that get no gated copy (`mark_taken_out`). Empty on any doubt."""
    try:
        agents = json.loads(_get_taken_out_path().read_text(encoding="utf-8")).get("agents")
    except (OSError, ValueError, AttributeError):
        return frozenset()
    return frozenset(a for a in agents if isinstance(a, str)) if isinstance(agents, list) else frozenset()


def mark_taken_out(agent: str, is_taken_out: bool = True) -> None:
    """Probe was taken out of `agent` (its skills removed: uninstall, tracking off) or put back (an install's skills
    step, `is_taken_out=False`). A taken-out agent's gated copy is pruned and never re-added until it is put back.
    Never raises."""
    try:
        agents = set(load_taken_out())
        if (agent in agents) == is_taken_out:
            return
        agents = agents | {agent} if is_taken_out else agents - {agent}
        path = _get_taken_out_path()
        if not agents:
            path.unlink(missing_ok=True)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        staging = path.with_name(f".{path.name}.{os.getpid()}")
        staging.write_text(json.dumps({"agents": sorted(agents)}) + "\n", encoding="utf-8")
        os.replace(staging, path)
    except Exception:  # noqa: BLE001 -- a lost mark only means the next answer decides
        return


def fetch_allowed_gated(base_url: str, key: KeyHeaders, timeout: float = FETCH_TIMEOUT_S) -> "tuple[str, ...] | None":
    """The server's list; () for a sure no (`_DENIED_STATUSES`); None when unknown (offline, a 5xx, a
    redirect, a body that is not the list). Never raises."""
    import urllib.error
    import urllib.request

    try:
        from probe.foundation.credential_http.credential_http import open_request
        from probe.foundation.tls.tls import ssl_context

        request = urllib.request.Request(base_url.rstrip("/") + GATED_SKILLS_PATH,
                                         headers={**key.get_auth_headers(), "User-Agent": "probe-cli"})
        with open_request(request, timeout=timeout, context=ssl_context()) as response:
            body = json.loads(response.read(64 * 1024) or b"{}")
    except urllib.error.HTTPError as exc:
        return () if exc.code in _DENIED_STATUSES else None
    except Exception:  # noqa: BLE001 -- offline, a timeout, a bad body: no answer
        return None
    skills = body.get("skills") if isinstance(body, dict) else None
    if not isinstance(skills, list):
        return None
    return tuple(s for s in skills if isinstance(s, str))


def get_own_skills_dir(harness, env: "dict[str, str] | None" = None) -> "Path | None":
    """The agent's own skills folder: its home's `skills/`, or the row's `home.skills` (Antigravity's
    `~/.gemini/config/skills`: `~/.gemini/skills` is Gemini CLI's too). None with no home."""
    home = harness.home_dir(env) if harness is not None else None
    return None if home is None else home / ((harness.home or {}).get("skills") or "skills")


def get_gated_root(harness, env: "dict[str, str] | None" = None) -> "Path | None":
    """Where `harness` keeps the gated copies alone (`CAPABILITY_GATED_SKILLS`: Codex's, pi's, Kimi Code's and
    Cursor's own `skills/`): None where its root skills hold them (Claude Code's, copied with the plugin's skills)
    or it takes none."""
    from probe.foundation.harness_registry.harness_registry import CAPABILITY_GATED_SKILLS, CAPABILITY_ROOT_SKILLS

    if harness is None or harness.can(CAPABILITY_ROOT_SKILLS) or not harness.can(CAPABILITY_GATED_SKILLS):
        return None
    return get_own_skills_dir(harness, env)


def get_gated_copies_root(harness, env: "dict[str, str] | None" = None) -> "Path | None":
    """Where `harness` keeps its gated copies, alone (`get_gated_root`) or beside its root skills (Claude Code's
    `skills/`, which its plugin's session-start sync keeps too); None where it takes none."""
    from probe.foundation.harness_registry.harness_registry import CAPABILITY_GATED_SKILLS, CAPABILITY_ROOT_SKILLS

    if harness is None or not harness.can(CAPABILITY_GATED_SKILLS):
        return None
    if not harness.can(CAPABILITY_ROOT_SKILLS):
        return get_gated_root(harness, env)
    return get_own_skills_dir(harness, env)


def find_release_plugin() -> "Path | None":
    """This CLI release's `probe` plugin folder holding `gated-skills/`: the wheel's shared data (the
    environment's prefix, its data scheme, or the user base), else the checkout this code runs from. The same
    folders the Probe service copies Codex's hook routes from (`service.hooks.proxy.copies`)."""
    import site
    import sysconfig

    data = [sys.prefix, sysconfig.get_path("data"), site.getuserbase()]
    found = [Path(d) / "share" / "probe-research" / "plugins" / "probe" for d in dict.fromkeys(data) if d]
    found.append(Path(__file__).resolve().parents[4] / "plugins" / "probe")
    return next((folder for folder in found if (folder / core.GATED_SKILLS_DIR).is_dir()), None)


def apply_gated_copies(env: "dict[str, str] | None" = None) -> None:
    """Every installed agent that takes gated copies (all six: Claude Code, Codex, pi, Kimi Code, Cursor, Antigravity) gets
    exactly the kept answer's, from this release's plugin folder, now; only gated copies are added or pruned. An
    agent whose home is not on this computer is skipped, and one Probe was taken out of (`load_taken_out`) keeps
    none. Never raises."""
    try:
        from probe.foundation.harness_registry import get_registry

        source = find_release_plugin()
        if source is None:
            return
        taken_out = load_taken_out()
        for harness in get_registry().all():
            root = get_gated_copies_root(harness, env)
            if root is not None and root.parent.is_dir():
                # An agent Probe was taken out of keeps none: its copy, if any, is pruned.
                core.apply_gated(root, source, allowed_gated=frozenset() if harness.id in taken_out else None)
    except Exception:  # noqa: BLE001 -- the session-start sync does the same work next time
        return


def keep_gated_skills(base_url: str, key: KeyHeaders, *, is_sign_in: bool = False) -> bool:
    """Ask, and keep the answer for the hook. No answer keeps the last one, except at a sign-in, which may be
    another person's: then the kept answer goes (fail closed). True when an answer was kept. Never raises."""
    try:
        allowed = fetch_allowed_gated(base_url, key)
        if allowed is None:
            if is_sign_in:
                core.clear_allowed_gated()
                apply_gated_copies()
            return False
        core.save_allowed_gated(allowed)
        apply_gated_copies()
        return True
    except Exception:  # noqa: BLE001 -- the hook then reads no answer: no gated skill
        return False


def is_refresh_due(now: "float | None" = None) -> bool:
    """No kept answer, an unreadable one, or one older than REFRESH_S."""
    try:
        at = json.loads(core.get_gated_cache_path().read_text(encoding="utf-8"))["at"]
        age = (time.time() if now is None else now) - float(at)
    except Exception:  # noqa: BLE001
        return True
    return not 0 <= age < REFRESH_S


def refresh_if_due(base_url: str, key: "KeyHeaders | None") -> None:
    """The daemon poll's refresh: ask only when the kept answer is due and this process has not just failed."""
    global _next_try_at
    if key is None or time.monotonic() < _next_try_at or not is_refresh_due():
        return
    if not keep_gated_skills(base_url, key):
        _next_try_at = time.monotonic() + RETRY_AFTER_FAILURE_S
