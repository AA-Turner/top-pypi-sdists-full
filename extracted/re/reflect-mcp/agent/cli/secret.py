# @scry.entry
# id: code.reflect-secret-cli~fea84d89
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:secrets"
#   - "secrets"
#   - "scope:cli"
#   - "cli"
#   - "topic:redaction"
#   - "redaction"
#   - "reflect-secret"
# summary: >
#   `reflect secret`, the way an agent uses a secret without seeing it.
#   `ls` prints the names, sizes and times of agent/secrets/ (never a
#   value); `check <name>` reports ok or missing (exit 0 or 1); `put
#   <name>` saves stdin as a mode-600 file through the Drop secret writer;
#   `exec VAR=name [...] -- cmd args` runs cmd with no shell and each value
#   in its environment, and passes the child's stdout and stderr through a
#   filter that swaps every secret value (the loaded ones at any length,
#   and every known one) for [secret:<name>], so `curl -v` or `set -x`
#   output comes back redacted. Limits: a value the child writes to a file,
#   or sends in another encoding (base64), is not filtered. Also: reflect
#   secret exec, secret helper, use a secret in a command, curl with a
#   token, secret ls, secret put, save a generated secret, output
#   redaction, U2, Q275.
# rationale: >
#   Agents read secrets with $(cat agent/secrets/x), which prints the value
#   under curl -v, set -x or an echoing server. The helper gives them a way
#   to use a value that keeps it out of the tool result, and is the form
#   the secret-folder hook (U3) will allow (design.secret-read-guard~35cb14f5
#   section 3a, originator answer d on question 275).
# applies: >
#   using an API token in a curl command, saving a generated secret,
#   checking a dropped secret arrived, listing secret names, rewriting a
#   cat agent/secrets command
# seeded_questions:
#   - "How do I use a secret in a command without printing it?"
#   - "reflect secret exec curl token"
#   - "How do I save a generated secret?"
#   - "How do I check a secret exists without reading it?"
# depends_on:
#   - "design.secret-read-guard~35cb14f5"
#   - "code.secret-redact~157fe8cf"
# @scry.entry.end
"""`reflect secret`: list, check, save and use secrets without printing them."""
from __future__ import annotations

import datetime as dt
import os
import re
import subprocess
import sys
import threading
from pathlib import Path
from typing import IO, Sequence

from agent.lib import secret_redact

ASSIGN_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)=([a-z0-9][a-z0-9._-]{0,80})$")


def _dir() -> Path:
    return secret_redact.secrets_dir()


def _valid(name: str) -> bool:
    from agent.dashboard.core.secrets import valid_name  # noqa: PLC0415
    return valid_name(name)


def _when(path: Path) -> str:
    t = dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc)
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def cmd_ls(out: IO[str] = sys.stdout) -> int:
    d = _dir()
    try:
        files = sorted(p for p in d.iterdir()
                       if p.is_file() and not p.name.startswith("."))
    except OSError as exc:
        print(f"reflect secret ls: cannot list {d}: {exc.strerror}", file=sys.stderr)
        return 1
    width = max((len(p.name) for p in files), default=4)
    for p in files:
        out.write(f"{p.name:<{width}}  {p.stat().st_size:>6} B  {_when(p)}\n")
    return 0


def cmd_check(name: str, out: IO[str] = sys.stdout) -> int:
    if not _valid(name):
        print(f"reflect secret check: not a secret name: {name!r}", file=sys.stderr)
        return 2
    p = _dir() / name
    if not p.is_file():
        out.write(f"missing {name}\n")
        return 1
    size = p.stat().st_size
    if not p.read_bytes().strip():
        out.write(f"empty {name}\n")
        return 1
    out.write(f"ok {name} {size} B {_when(p)}\n")
    return 0


def cmd_put(name: str, replace: bool, data: str | None = None,
            out: IO[str] = sys.stdout) -> int:
    from agent.dashboard.core import secrets as core  # noqa: PLC0415
    value = sys.stdin.read() if data is None else data
    d = _dir()
    d.mkdir(parents=True, exist_ok=True)
    try:
        res = core.save(d, name, value, overwrite=replace)
    except core.SecretError as exc:
        print(f"reflect secret put: {exc.message}", file=sys.stderr)
        return 1
    verb = "replaced" if res["replaced"] else "saved"
    out.write(f"{verb} {res['name']} {res['bytes']} B mode 600\n")
    return 0


def split_exec_args(args: Sequence[str]) -> tuple[list[tuple[str, str]], list[str]]:
    """Leading VAR=name tokens, then the command."""
    assigns: list[tuple[str, str]] = []
    i = 0
    while i < len(args) and args[i] != "--":
        m = ASSIGN_RE.match(args[i])
        if not m:
            break
        assigns.append((m.group(1), m.group(2)))
        i += 1
    if i < len(args) and args[i] == "--":
        i += 1
    return assigns, list(args[i:])


def _extra_forms(value: str, name: str) -> list[tuple[str, str]]:
    forms = [(value, name)]
    for line in value.splitlines():
        line = line.strip()
        if len(line) >= 12 and line != value:
            forms.append((line, name))
    return forms


def _pump(src: IO[bytes], dst: IO[str], extra: list[tuple[str, str]]) -> None:
    for raw in iter(src.readline, b""):
        text = raw.decode("utf-8", errors="replace")
        red, _ = secret_redact.redact(text, extra=extra)
        dst.write(red)
        dst.flush()
    src.close()


def cmd_exec(args: Sequence[str], out: IO[str] = sys.stdout,
             err: IO[str] = sys.stderr) -> int:
    assigns, cmd = split_exec_args(args)
    if not assigns or not cmd:
        print("usage: reflect secret exec VAR=name [VAR=name ...] -- cmd [args]",
              file=sys.stderr)
        return 2
    d = _dir()
    env = dict(os.environ)
    extra: list[tuple[str, str]] = []
    for var, name in assigns:
        p = d / name
        if not _valid(name) or not p.is_file():
            print(f"reflect secret exec: no secret named {name!r}", file=sys.stderr)
            return 2
        value = p.read_text(errors="replace").strip()
        if not value:
            print(f"reflect secret exec: secret {name!r} is empty", file=sys.stderr)
            return 2
        env[var] = value
        extra.extend(_extra_forms(value, name))
    try:
        child = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE)
    except OSError as exc:
        print(f"reflect secret exec: cannot run {cmd[0]!r}: {exc.strerror}",
              file=sys.stderr)
        return 127
    threads = [threading.Thread(target=_pump, args=(child.stdout, out, extra)),
               threading.Thread(target=_pump, args=(child.stderr, err, extra))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return child.wait()
