"""Bot addressing engine — deterministic "@Name" parsing (Rule 12 engine).

Strategy lives in ``defaults/skills/_meta/bot-addressing/config/addressing.yaml``:
which characters start an address, which aliases hand a thread back to the
main agent, whether channel mentions stick. This module only executes it.

The parse is Unicode-aware and never an LLM judgement: the token after the
prefix character must equal a bot's key, its display name, or the name with
spaces removed (all ``casefold``-ed), and must be followed by the end of the
text or a non-word character. Longest match wins.
"""

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import dataclass

log = logging.getLogger(__name__)

_SKILL = "bot-addressing"
_CONFIG = "addressing.yaml"

# Structural fail-open defaults — the feature's own identifiers, not tunable
# strategy: without them "@" addressing could not exist at all. The YAML is
# where a different prefix or extra aliases belong.
_DEFAULT_PREFIXES = ("@",)
_DEFAULT_CLEAR = ("main",)

# Characters that may sit INSIDE an addressed name/key besides letters/digits.
_NAME_JOINERS = frozenset({"-", "_"})
# Trailing punctuation allowed right after the name ("@Scout: do X").
_TRAILERS = frozenset({":", ",", ";", "!", "?", "."})  # arch:deterministic — address tokenization (punctuation that may follow a name), not content strategy


@dataclass(frozen=True)
class AddressingConfig:
    prefixes: tuple[str, ...] = _DEFAULT_PREFIXES
    clear_aliases: frozenset[str] = frozenset(_DEFAULT_CLEAR)
    sticky_on_channels: bool = True
    loaded: bool = False


@dataclass(frozen=True)
class Addressing:
    """Result of :func:`parse_addressing`.

    ``agent_key`` — the addressed bot's key, or None. ``clear`` — the message
    addressed the main agent (an alias), i.e. "unbind". ``body`` — the text
    with the leading address removed (unchanged when nothing matched).
    ``matched`` — the literal token consumed, "" when none.
    """

    agent_key: str | None
    clear: bool
    body: str
    matched: str = ""

    @property
    def addressed(self) -> bool:
        return self.agent_key is not None or self.clear


def load_addressing(skill_loader: object | None) -> AddressingConfig:
    """Read ``addressing.yaml`` through the skill loader. Never raises."""
    loader_fn = getattr(skill_loader, "load_skill_config_file", None)
    if loader_fn is None:
        return AddressingConfig()
    try:
        raw = loader_fn(_SKILL, _CONFIG)
    except Exception:
        log.warning("bot-addressing: addressing.yaml unreadable — failing open to '@' + 'main'")
        return AddressingConfig()
    if not isinstance(raw, dict):
        log.warning("bot-addressing: addressing.yaml missing or not a mapping — failing open to '@' + 'main'")
        return AddressingConfig()

    prefixes_raw = raw.get("prefix_chars")
    prefixes = tuple(
        p for p in (prefixes_raw if isinstance(prefixes_raw, list) else [])
        if isinstance(p, str) and len(p) == 1 and not p.isspace()
    ) or _DEFAULT_PREFIXES

    aliases: set[str] = set()
    clear_raw = raw.get("clear_aliases")
    if isinstance(clear_raw, dict):
        for words in clear_raw.values():
            if isinstance(words, list):
                aliases.update(w.strip().casefold() for w in words if isinstance(w, str) and w.strip())
    elif isinstance(clear_raw, list):
        aliases.update(w.strip().casefold() for w in clear_raw if isinstance(w, str) and w.strip())
    if not aliases:
        aliases = set(_DEFAULT_CLEAR)

    sticky = raw.get("sticky_on_channels")
    return AddressingConfig(
        prefixes=prefixes,
        clear_aliases=frozenset(aliases),
        sticky_on_channels=bool(sticky) if isinstance(sticky, bool) else True,
        loaded=True,
    )


def _candidates(key: str, name: str) -> set[str]:
    """Every spelling that addresses one bot, casefolded."""
    out = {key.casefold()}
    n = (name or "").strip()
    if n:
        out.add(n.casefold())
        out.add("".join(n.split()).casefold())
    return {c for c in out if c}


def _boundary_ok(text: str, end: int) -> bool:
    """The address must end at the text's end or before a non-word char."""
    if end >= len(text):
        return True
    ch = text[end]
    return not (ch.isalnum() or ch in _NAME_JOINERS)


def parse_addressing(
    text: str,
    roster: Iterable[tuple[str, str]],
    config: AddressingConfig | None = None,
) -> Addressing:
    """Resolve a leading ``@Name`` against ``roster`` (``(key, display name)``
    pairs). Returns ``Addressing(None, False, text)`` when the message does
    not start with an address — including when it names a bot that does not
    exist, which is left for the model to answer as text (Rule 16: nothing
    was routed, so nothing claims to have been).
    """
    cfg = config or AddressingConfig()
    if not text:
        return Addressing(None, False, text or "")
    stripped = text.lstrip()
    lead = len(text) - len(stripped)
    if not stripped or stripped[0] not in cfg.prefixes:
        return Addressing(None, False, text)

    after = stripped[1:]
    folded = after.casefold()

    # Clear aliases first — "@main" must never be shadowed by a bot literally
    # named "main" (the roster cannot contain the main agent).
    for alias in sorted(cfg.clear_aliases, key=len, reverse=True):
        if folded.startswith(alias) and _boundary_ok(after, len(alias)):
            body = _strip_after(after, len(alias))
            return Addressing(None, True, body, matched=stripped[: 1 + len(alias)])

    best_key: str | None = None
    best_len = 0
    for key, name in roster:
        if not isinstance(key, str) or not key:
            continue
        for cand in _candidates(key, name if isinstance(name, str) else ""):
            if len(cand) > best_len and folded.startswith(cand) and _boundary_ok(after, len(cand)):
                best_key, best_len = key, len(cand)
    if best_key is None:
        return Addressing(None, False, text)
    body = _strip_after(after, best_len)
    matched = text[lead: lead + 1 + best_len]
    return Addressing(best_key, False, body, matched=matched)


def _strip_after(after: str, n: int) -> str:
    rest = after[n:]
    if rest and rest[0] in _TRAILERS:
        rest = rest[1:]
    return rest.lstrip()
