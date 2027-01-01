# @scry.entry
# id: code.secret-redact~157fe8cf
# kind: code
# status: active
# weight: 0.9
# tags:
#   - "topic:secrets"
#   - "secrets"
#   - "topic:redaction"
#   - "redaction"
#   - "topic:voice"
#   - "voice"
#   - "topic:inbox"
#   - "inbox"
#   - "scope:lib"
#   - "lib"
# summary: >
#   Finds and replaces secret values in text. Loads the values of the files
#   in agent/secrets/ (or REFLECT_SECRETS_DIR), cached by each file's name,
#   size and mtime, and offers redact(text) -> (text, names), which swaps
#   each value for [secret:<name>], and find(text) -> names. A value counts
#   at 12 characters or more and must look like a credential (no spaces,
#   not a URL, letters and digits or 24+ characters); files named as ids,
#   URLs, handles or regions are skipped; a secret saved
#   through the Drop secret form (.drop-log.jsonl) counts whole from 4
#   characters. Values under 12 characters match only as a whole word.
#   Used by the voice relay (ask results) and the inbox send validator
#   (secret_value_in_message), and by reflect secret exec. Also: redact
#   secret, secret_redact, secret filter, [secret:name], known values,
#   voice readback, inbox send refusal, output filter, U1, Q274.
# rationale: >
#   Secret values must not leave the box by voice speech or email (the
#   2026-12-18 hello read-back). One module serves every exit so the rule
#   for what counts as a secret value lives in one place (design
#   design.secret-read-guard~35cb14f5 section 3c, originator answer a on
#   question 274).
# applies: >
#   redacting a secret from text, refusing a message that holds a secret,
#   filtering command output for secrets, changing what counts as a secret
#   value, debugging a [secret:name] replacement or a false match
# seeded_questions:
#   - "How are secret values redacted from voice results?"
#   - "Why was my inbox send refused for a secret value?"
#   - "secret_redact redact find known values"
#   - "What is the minimum length of a redacted secret?"
# depends_on:
#   - "design.secret-read-guard~35cb14f5"
# @scry.entry.end
"""Find and replace secret values in text (secret read guard, U1).

Never log or print a value from this module; only names leave it.
"""
from __future__ import annotations

import json
import os
import re
import threading
from pathlib import Path
from typing import Iterable

ENV_DIR = "REFLECT_SECRETS_DIR"
FLOOR = 12
DROP_FLOOR = 4
MAX_FILE = 64 * 1024
SKIP_SUFFIXES = (".log", ".jsonl", ".lock", ".pub", ".md", ".py")
DROP_LOG = ".drop-log.jsonl"
# Files that hold identifiers or addresses, not credentials: an account id
# or a webhook URL appears in ordinary reports and must not refuse them.
NOT_SECRET_SUFFIXES = ("url", "_id", "-id", ".handle", ".region", ".auth_email")
_KV = re.compile(r"^\s*(?:export\s+)?[A-Za-z_][A-Za-z0-9_.\-]*\s*[:=]\s*(.+?)\s*$")
_WORD = r"A-Za-z0-9_\-"

_lock = threading.Lock()
_cache: dict = {"dir": None, "key": None, "values": [], "rx": None}


def secrets_dir() -> Path:
    env = os.environ.get(ENV_DIR, "").strip()
    if env:
        return Path(env)
    from agent.lib.root import resolve_project_root  # noqa: PLC0415
    return resolve_project_root() / "agent" / "secrets"


def _looks_like_credential(v: str) -> bool:
    if len(v) < FLOOR or any(c.isspace() for c in v):
        return False
    if v.lower().startswith(("http://", "https://")):
        return False
    letters = any(c.isalpha() for c in v)
    digits = any(c.isdigit() for c in v)
    return (letters and digits) or len(v) >= 24


def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"":
        v = v[1:-1]
    return v


def _json_strings(obj) -> Iterable[str]:
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for x in obj.values():
            yield from _json_strings(x)
    elif isinstance(obj, list):
        for x in obj:
            yield from _json_strings(x)


def values_of(text: str) -> set[str]:
    """Credential-like values in one file's text (whole, lines, KEY=VALUE, JSON)."""
    out: set[str] = set()
    whole = text.strip()
    cands = [whole]
    try:
        cands.extend(_json_strings(json.loads(whole)))
    except ValueError:
        pass
    for line in whole.splitlines():
        cands.append(line.strip())
        m = _KV.match(line)
        if m:
            cands.append(_unquote(m.group(1)))
    for c in cands:
        if _looks_like_credential(c):
            out.add(c)
    return out


def _dropped_names(d: Path) -> set[str]:
    names: set[str] = set()
    try:
        for line in (d / DROP_LOG).read_text().splitlines():
            try:
                names.add(json.loads(line)["name"])
            except (ValueError, KeyError, TypeError):
                continue
    except OSError:
        pass
    return names


def _scan_key(d: Path) -> tuple:
    try:
        return tuple(sorted((e.name, e.stat().st_size, e.stat().st_mtime_ns)
                            for e in os.scandir(d) if e.is_file()))
    except OSError:
        return ()


def _load(d: Path) -> list[tuple[str, str]]:
    dropped = _dropped_names(d)
    pairs: dict[str, str] = {}
    try:
        entries = sorted(os.scandir(d), key=lambda e: e.name)
    except OSError:
        return []
    for e in entries:
        if (not e.is_file() or e.name.startswith(".")
                or e.name.endswith(SKIP_SUFFIXES + NOT_SECRET_SUFFIXES)):
            continue
        try:
            if e.stat().st_size > MAX_FILE:
                continue
            text = Path(e.path).read_text(errors="strict")
        except (OSError, UnicodeDecodeError):
            continue
        found = values_of(text)
        if e.name in dropped and len(text.strip()) >= DROP_FLOOR:
            found.add(text.strip())
        for v in found:
            pairs.setdefault(v, e.name)
    return sorted(pairs.items(), key=lambda p: -len(p[0]))


def _compile(values: list[tuple[str, str]]):
    if not values:
        return None
    parts = []
    for v, _ in values:
        esc = re.escape(v)
        parts.append(esc if len(v) >= FLOOR else rf"(?<![{_WORD}]){esc}(?![{_WORD}])")
    return re.compile("|".join(parts))


def known(d: Path | None = None) -> tuple[list[tuple[str, str]], "re.Pattern | None"]:
    """(value, name) pairs, longest first, and their pattern; cached."""
    d = Path(d) if d is not None else secrets_dir()
    key = _scan_key(d)
    with _lock:
        if _cache["dir"] == str(d) and _cache["key"] == key:
            return _cache["values"], _cache["rx"]
        values = _load(d)
        rx = _compile(values)
        _cache.update(dir=str(d), key=key, values=values, rx=rx)
        return values, rx


def redact(text: str, d: Path | None = None,
           extra: Iterable[tuple[str, str]] = ()) -> tuple[str, list[str]]:
    """Replace each known value with [secret:<name>]; return (text, names).

    ``extra`` adds (value, name) pairs that count whatever their length,
    for a caller that knows exactly which values it loaded.
    """
    if not text:
        return text, []
    values, rx = known(d)
    lookup = dict(values)
    extra = [(v, n) for v, n in extra if v]
    if extra:
        lookup.update(dict(extra))
        allv = sorted(lookup.items(), key=lambda p: -len(p[0]))
        parts = [re.escape(v) for v, _ in extra]
        base = _compile(allv)
        rx = re.compile("|".join([base.pattern] + parts)) if base else None
    if rx is None:
        return text, []
    names: list[str] = []

    def _sub(m: "re.Match") -> str:
        name = lookup.get(m.group(0), "unknown")
        if name not in names:
            names.append(name)
        return f"[secret:{name}]"

    return rx.sub(_sub, text), names


def find(text: str, d: Path | None = None) -> list[str]:
    """Names of the secrets whose values appear in ``text``."""
    return redact(text, d)[1]
