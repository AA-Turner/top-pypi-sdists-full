# @scry.entry
# id: code.demo-box-weblabs~ff9b6168
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:demo-boxes", "demo-boxes", "topic:weblab", "weblab", "topic:pre-launch-checks", "pre-launch-checks"]
# summary: >
#   A demo box's weblab box defaults: the treatments the originator (the
#   user with the inbox role) has chosen on this box, read at provision time
#   and written as REFLECT_WL_<KEY> lines in the box's reflect.env, for the
#   flags the box's installed version has. HELD lists the flags kept at the
#   code default because they add a paid call no cap covers. apply() puts
#   the set on a running box and restarts its two services. Also:
#   python -m agent.lib.demo_boxes.weblabs <ip>, REFLECT_WL, box default,
#   push-haiku-summary, voice-ask-router, voice-scry-sql.
# rationale: >
#   Demo attendees should see reflect as the originator runs it, without a
#   flag that spends without a limit on the box's keys.
# applies: >
#   provisioning a demo box, changing which weblabs demo boxes get,
#   releasing a held flag, applying weblabs to a live demo box
# seeded_questions:
#   - "Which weblab treatments do demo boxes get?"
#   - "Why is a weblab held back on demo boxes?"
#   - "How do I apply weblabs to a running demo box?"
# @scry.entry.end
"""The originator's weblab treatments as box defaults on a demo box."""
from __future__ import annotations

import json
import shlex
import sys
from pathlib import Path

from agent.dashboard import weblab
from agent.lib import users

from . import config

# Kept at the code default on demo boxes: each adds a Claude call with the
# box's key that the box's version counts against no spend cap (pre-launch
# check 1, wake.md Entry 0029; checked against 0.10.1298 on 2026-12-31).
HELD = {
    "push-haiku-summary": "one Claude call per push, under no spend cap on a box",
    "voice-ask-router": "one Claude call per new ask, under no spend cap on a box",
    "voice-scry-sql": "its query tool (T2) calls Claude, under no spend cap on a box",
}

# Run on the box with its installed Python: what flags it has.
_LIST_FLAGS = (
    "/root/.local/share/uv/tools/reflect-mcp/bin/python -c "
    + shlex.quote("import json; from agent.dashboard import weblab as w; "
                  "print(json.dumps({f.key: [f.env_var, list(f.treatment_keys)] for f in w.FLAGS}))")
)


def originator_treatments(root: Path) -> dict[str, str]:
    """The overrides of this box's originator (the inbox role)."""
    out: dict[str, str] = {}
    for email in sorted(users.inbox_emails(users_file=root / "agent" / "secrets" / "users.yaml")):
        out.update(weblab.user_overrides(root, email))
    return out


def installed_flags(ssh, ip: str) -> dict[str, list]:
    """key -> [env var, treatments] of the version on the box; {} if unreadable."""
    try:
        return dict(json.loads(ssh(ip, _LIST_FLAGS, 60).strip().splitlines()[-1]))
    except Exception as exc:  # noqa: BLE001 - the box still works on code defaults
        print(f"warning: could not list the weblabs on {ip} ({type(exc).__name__})", file=sys.stderr)
        return {}


def env_lines(treatments: dict[str, str], installed: dict[str, list]) -> str:
    """REFLECT_WL_ lines, without held flags and flags or arms the box lacks."""
    lines = []
    for key, arm in sorted(treatments.items()):
        flag = installed.get(key)
        if key not in HELD and flag and arm in flag[1]:
            lines.append(f"{flag[0]}={arm}\n")
    return "".join(lines)


def lines_for_box(ssh, ip: str, root: "Path | None" = None) -> str:
    return env_lines(originator_treatments(root or config.root()), installed_flags(ssh, ip))


def apply(ip: str, *, _ssh_fn=None, _scp_fn=None, root: "Path | None" = None) -> str:
    """Replace a running box's REFLECT_WL_ lines with today's set and restart
    the two services that read reflect.env. Returns the lines written."""
    from . import boxsetup

    ssh = _ssh_fn or boxsetup._ssh._ssh_run
    scp = _scp_fn or boxsetup._ssh._scp_file
    lines = lines_for_box(ssh, ip, root)
    if not lines:
        raise RuntimeError("no weblab line to write; the box was not changed")
    env = f"{config.BOX_ROOT}/agent/runtime/reflect.env"
    boxsetup._put(ssh, scp, ip, lines, f"{env}.weblabs")
    ssh(ip, f"sed -i '/^REFLECT_WL_/d' {env} && cat {env}.weblabs >> {env} && rm {env}.weblabs", 30)
    ssh(ip, "systemctl restart reflect-dash reflect-dispatch", 60)
    boxsetup.wait_local_health(ip, _ssh_fn=ssh)
    return lines


if __name__ == "__main__":
    from . import boxsetup

    boxsetup.use_ssh_key()
    print(apply(sys.argv[1]), end="")
