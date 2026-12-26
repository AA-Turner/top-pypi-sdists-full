"""PII redaction primitives — strip sensitive content before persistence.

Phase B (2026-05-04 night-21) — closes scale-architecture.md P0 lever
#8: "Strips emails, phone numbers, credit cards, tokens from logs,
decision rationales, and activity events before persistence."

The motivating failure mode: every persistent log surface
(``DecisionLogger``, ``ActivityLogger``, ``ErrorLogger``) accepts
free-form ``details`` dicts + ``message`` / ``rationale`` strings
that can carry whatever the caller passes through. A debug print of
a request body lands in the decision log; an exception trace landing
in error_logs may include the user's email or API key. Once the row
is persisted, exporting the database (vault zip / GDPR data export /
shared with support) leaks that PII.

This module is the canonical home for redaction primitives:

  * ``redact(text)`` — string in, redacted string out. Replaces
    matches with the structured marker ``[REDACTED:<kind>]`` so a
    reader can tell what type of PII was scrubbed without leaking
    the value.
  * ``redact_value(v)`` — recursive variant for arbitrary JSON-shaped
    values (dict / list / str / scalar). Keys are NOT redacted (they
    classify the data); values are.
  * ``RedactionStats`` — count of each kind redacted in the last call.
    Used by tests to assert "X email found and replaced" without
    parsing the redacted output.
  * ``apply_to_logger_row(...)`` — opinionated helper that takes a
    ``message``, ``details`` (dict), and ``traceback`` and returns
    the redacted versions ready to persist. The three loggers
    (decisions / activity / errors) each call this with the fields
    they own.

Patterns covered (in regex matching order — most specific first):

  * Bearer tokens: ``Authorization: Bearer <opaque>`` headers, OAuth
    refresh tokens.
  * API key prefixes: ``sk-...``, ``ghp_...``, ``xoxp-...``,
    ``xoxb-...``, ``Bearer eyJ...`` — vendor-specific tokens that
    have public prefix conventions. We match the prefix + opaque
    body; the prefix itself becomes part of the kind tag.
  * The app's OWN secret formats (§9.19): Telegram bot tokens
    (``<digits>:<body>``, incl. the ``api.telegram.org/bot<TOKEN>``
    URL form), Discord bot tokens, xAI ``xai-``, Meta/WhatsApp-Cloud
    ``EAA...``, Matrix ``syt_``/``syr_``, Google OAuth refresh ``1//``,
    Stripe ``sk_live_``/``rk_live_``, webhook ``whsec_``. A 10-channel
    product stores these, and a pattern set that covered only cloud-LLM
    vendor prefixes left the DOMINANT secret class unredacted.
  * KNOWN secret VALUES (§9.19 second half, 2026-07-18): formats with
    NO distinctive shape (generic webhook secrets, Bot Framework client
    secrets, passwords) cannot be pattern-matched — but the app has
    ground truth: they live in the ``CredentialStore``. The store
    registers every secret-shaped value it holds via
    ``register_known_secret_values`` (on load and on every ``set``),
    and ``redact`` scrubs any registered literal wherever it appears,
    regardless of format. Registration is process-lifetime and
    append-only: a rotated-away value in a late log line is still a
    secret, so deletion never un-registers. Cost is bounded — one
    compiled alternation (longest-first, rebuilt only on registration)
    scanned once per line.
  * Credit cards: 13-19 digit sequences with optional dashes/spaces
    that pass Luhn checksum validation. Luhn-validated to avoid
    false positives on long numeric IDs (timestamps, hashes).
  * SSN-style: 3-2-4 dash-separated US SSN format. Conservative —
    only the canonical ``XXX-XX-XXXX`` shape; raw 9-digit numbers
    without dashes are not flagged (would over-match phone numbers,
    order IDs, etc).
  * Phone numbers: international (+CC...) and US (XXX-XXX-XXXX) formats.
  * Email addresses: standard RFC 5322 simplified pattern.

Architectural decisions baked into this module:

  * **Marker, not deletion.** Replacing with ``[REDACTED:email]`` is
    strictly better for debuggability than deletion — you can tell
    SOMETHING was there + WHAT KIND of thing without leaking the
    value. Future support workflows can ask the user "the email at
    log row 42 was redacted; was it your email or an external
    address?" without seeing the value.
  * **Match order matters.** API tokens scanned BEFORE Bearer tokens
    BEFORE credit cards (since a stripe token starts with ``sk_live_``
    + base64 chars that could partially match a credit card).
    Email scanned LAST so other patterns within an email's domain
    (e.g. an `id@subdomain.example.com` that looks vaguely
    phone-like) get caught first.
  * **Pure functions, one deliberate exception.** ``redact`` +
    ``redact_value`` have no side effects and are deterministic GIVEN
    the known-value registry state; the registry itself is the one
    piece of module state, append-only for the process lifetime, and
    exists because format-less secrets are unmatchable without ground
    truth. Loggers call them at the persistence boundary; per-call
    cost is bounded by string length.
  * **Conservative defaults.** Better to over-redact than under-redact
    in a privacy-critical surface. Tests assert the obvious patterns
    (``foo@bar.com`` etc.) — false positives on log content are
    acceptable since the log row is still readable, just with markers.

What this module deliberately does NOT cover:

  * **Names + addresses + arbitrary PII.** Detecting "Romanas Wolfsborg"
    as a name requires NLP or a vault lookup; both are out of scope
    for a pure regex module. The user's name is in USER.md and will
    appear in many legitimate log lines (briefings, observations);
    redacting it would destroy debug information. Keep the redactor
    focused on patterns with deterministic shape.
  * **Free-text content of vault files.** The redactor scrubs LOG
    metadata, not the user's actual notes. If the user pastes their
    SSN into a journal entry, that's their prerogative — vault
    content is private to the user.
  * **Reversibility.** Once redacted, can't un-redact. Loggers that
    redact don't keep a key-store of original values. If a user
    needs the original for debugging, they can reproduce the request.

CI invariant: ``tests/arch/test_pii_redaction_wired.py`` (added in
the same session) AST-walks the three logger modules and asserts
each calls into ``apply_to_logger_row`` (or its building blocks)
on the user-supplied fields. Catches a future logger refactor that
forgets the redaction step.
"""

from __future__ import annotations

import re
import threading
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from typing import Any

# ── Patterns ─────────────────────────────────────────────────────────
#
# Order matters — most-specific pattern first. Each pattern carries
# its `kind` tag for the marker text.
#
# IMPORTANT: token patterns include common vendor prefixes. Adding a
# new vendor prefix is a one-line addition to ``_TOKEN_PATTERNS``.

# Bearer auth header — matches `Authorization: Bearer <opaque>` shape.
_RE_BEARER = re.compile(
    r"(?i)(?:authorization\s*:\s*)?bearer\s+([A-Za-z0-9._\-+/=]{16,})",
)

# Where a vendor token may start: not in the middle of a word. Without this,
# the end of an ordinary word reads as a prefix ("risk-to-humanity-and-more"
# holds ``sk-`` plus 20 allowed characters) and links lose half their address.
#
# Only a Latin letter blocks a match. A digit, ``_``, ``-`` or a script written
# without spaces does not, because a key can follow those directly. A letter
# that closes an escape ("%3D", a literal "\n", a terminal colour) is not part
# of a word either, so the key after it is still caught. When in doubt this
# redacts: a lost link is an annoyance, a key on disk is an incident.
_LATIN_LETTER = r"A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f\u0300-\u036f\u1e00-\u1eff"


def _word_start(prefix: str) -> str:
    """``prefix`` (a fixed-width pattern), only where a token may start.

    The check looks back from AFTER the prefix. Leading with it would cost the
    regex engine its fast search for the literal, on every log line."""
    return (
        prefix
        + rf"(?<!%[Cc][3-9]%[89ABab][0-9A-Fa-f]{prefix})"  # URL-encoded letter: p%C3%A5sk-
        + r"(?:"
        + rf"(?<![{_LATIN_LETTER}]{prefix})"
        + rf"|(?<=%[0-9A-Fa-f][0-9A-Fa-f]{prefix})"  # URL escape: %3D
        + rf"|(?<=%25[0-9A-Fa-f][0-9A-Fa-f]{prefix})"  # the same, encoded twice: %253D
        + rf"|(?<==[0-7][0-9A-Fa-f]{prefix})"  # quoted-printable mail: =3D
        + rf"|(?<=\\[bfnrt]{prefix})"  # a literal \n or \t in quoted text
        + rf"|(?<=\\x[0-7][0-9A-Fa-f]{prefix})"
        + rf"|(?<=\\u00[0-7][0-9A-Fa-f]{prefix})"
        + rf"|(?<=[\[;0-9]m{prefix})"  # terminal colour: ESC[32m
        + r")"
    )


# Vendor API key prefixes — public conventions. Format: prefix + base64-ish
# body. ≥20 char body cuts false positives on short identifiers like ``sk-1``.
#
# A prefix that can end an ordinary word goes through ``_word_start``. The
# others have no word to collide with, so they match anywhere: a boundary
# there would only miss a key glued to its label. The test file lists which
# group each kind is in, and a new kind must be added to one of them.
#
# A shape that is a long run FOLLOWED BY something (JWT, Discord, Telegram and
# ``_RE_EMAIL``) has the rest in one optional group. Written plainly, a run
# without the rest fails and is scanned again from each of its characters:
# 100,000 characters without a space held the caller for 13 seconds. With the
# optional group the run is read once and passed over. Such a match is not a
# hit, so read these patterns through ``_hits`` / ``_is_hit`` only. It finds the
# same text: a later start in the same run has the same rest and fails too.
_TOKEN_PATTERNS: list[tuple[str, re.Pattern]] = [
    # Anthropic
    ("anthropic_token",
     re.compile(_word_start(r"sk-ant-") + r"[A-Za-z0-9_-]{20,}")),
    # OpenAI (matches both legacy `sk-` and project `sk-proj-`)
    ("openai_token",
     re.compile(_word_start(r"sk-") + r"(?:proj-)?[A-Za-z0-9_-]{20,}")),
    # GitHub PAT / fine-grained PAT
    ("github_token",
     re.compile(_word_start(r"gh[pousr]_") + r"[A-Za-z0-9]{20,}")),
    # Slack bot/user/app tokens
    ("slack_token",
     re.compile(r"xox[baprs]-[A-Za-z0-9-]{20,}")),
    # Google API keys
    ("google_token",
     re.compile(r"AIza[A-Za-z0-9_-]{30,}")),
    # AWS access key IDs (the ID is not strictly a secret but pairs with one;
    # treat as PII).
    ("aws_token",
     re.compile(r"AKIA[A-Z0-9]{16}")),
    # JWT (3 base64-url segments separated by dots; standard shape)
    ("jwt_token",
     re.compile(r"eyJ[A-Za-z0-9_-]{10,}(\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})?")),
    # xAI (Grok) API keys
    ("xai_token",
     re.compile(r"xai-[A-Za-z0-9]{20,}")),
    # Meta / Facebook Graph tokens (WhatsApp Cloud API access tokens start EAA)
    ("meta_token",
     re.compile(r"EAA[A-Za-z0-9]{20,}")),
    # Matrix access tokens (syt_ / syr_)
    ("matrix_token",
     re.compile(r"sy[tr]_[A-Za-z0-9_\-=]{20,}")),
    # Google OAuth refresh tokens (canonical `1//` prefix)
    ("google_oauth_refresh",
     re.compile(_word_start(r"1//") + r"[A-Za-z0-9_\-]{20,}")),
    # Stripe live secret / restricted keys
    ("stripe_secret",
     re.compile(_word_start(r"[sr]k_live_") + r"[A-Za-z0-9]{20,}")),
    # Webhook signing secrets (Stripe/GitHub/generic `whsec_` convention)
    ("webhook_secret",
     re.compile(r"whsec_[A-Za-z0-9]{20,}")),
    # Discord bot tokens: base64(user_id).timestamp.hmac — three dot segments
    # of distinctive lengths. Scanned before the Telegram digit:body pattern.
    ("discord_token",
     re.compile(
         _word_start(r"[MNO]")
         + r"[A-Za-z0-9_-]{23,}(\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{27,})?")),
    # Telegram bot tokens: <digits>:<base64url body>. Deliberately NOT anchored
    # with \b — the token appears in the URL path as `bot<digits>:<body>`
    # (no word boundary after `bot`), which is exactly the leak vector
    # (an httpx error message carries `api.telegram.org/bot<TOKEN>/...`).
    # Last in the token group so more-specific vendor prefixes match first.
    ("telegram_token",
     re.compile(r"\d{6,}(:[A-Za-z0-9_-]{30,})?")),
]

# Credit card — 13-19 digits with optional space/dash separators.
# Luhn validation done in code (``_passes_luhn``).
_RE_CARD_CANDIDATE = re.compile(
    r"\b(?:\d[ -]?){13,19}\b",
)

# US SSN (canonical XXX-XX-XXXX shape — conservative).
_RE_SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")

# Phone numbers — international (+ prefix) or 10-digit US.
# Requires word boundaries to avoid grabbing chunks of larger numbers.
_RE_PHONE_INTL = re.compile(
    r"\+\d{1,3}[ -]?(?:\d[ -]?){7,12}\d",
)
_RE_PHONE_US = re.compile(
    # The boundary before the parens form is a non-word char OR start
    # of string — \b doesn't match between two non-word chars (start
    # of string and `(`), so we use (?<!\w) instead.
    r"(?<!\w)(?:\(\d{3}\)[ -]?|\d{3}[ -])\d{3}[ -]\d{4}\b",
)

# Email — simplified RFC 5322. Liberal enough to catch most real
# addresses, conservative enough to avoid grabbing arbitrary
# `<word>@<word>` strings. The domain is optional for speed only: read this
# through ``_hits`` / ``_is_hit``, as explained at ``_TOKEN_PATTERNS``.
_RE_EMAIL = re.compile(
    r"[A-Za-z0-9._%+\-]+(@[A-Za-z0-9.\-]+\.[A-Za-z]{2,})?",
)


def _is_hit(m: re.Match) -> bool:
    """False for a run that was read past, not found (see ``_TOKEN_PATTERNS``)."""
    return not m.re.groups or m.lastindex is not None


def _hits(pattern: re.Pattern, text: str) -> Iterator[re.Match]:
    return (m for m in pattern.finditer(text) if _is_hit(m))


# ── Known-value registry (§9.19 second half) ─────────────────────────
#
# Format-less secrets (a generic webhook secret, a Bot Framework client
# secret, an IMAP password) have no shape a pattern can match. The app
# has ground truth — those values live in the CredentialStore — so the
# store registers every secret-shaped VALUE it holds and ``redact``
# scrubs registered literals wherever they appear. Append-only for the
# process lifetime: rotation does not un-register (an old value in a
# late log line is still a secret). Mutation swaps in a freshly
# compiled alternation under a lock; readers see either the old or the
# new pattern (a plain attribute read — no reader lock needed).

# Floor guards against noisy/dangerous registrations: a very short
# value ("abc") as a global substring-replace would shred log
# readability and redact unrelated text.
_MIN_KNOWN_SECRET_LEN = 8

# Substrings that mark a credential-record KEY as secret-bearing. Same
# family as credentials._SECRET_KEYS but deliberately wider — this side
# only decides what gets REDACTED from logs (over-inclusion is safe;
# a redacted public_key costs nothing, an unredacted password is §9.19).
_KNOWN_SECRET_KEY_HINTS: tuple[str, ...] = (  # arch:deterministic — security vocabulary; pairs with credentials._SECRET_KEYS
    "token", "secret", "password", "passwd", "passphrase", "apikey",
    "api_key", "key", "credential", "auth",
)

_known_secret_values: set[str] = set()
_known_secret_re: re.Pattern | None = None
_known_lock = threading.Lock()


def register_known_secret_values(values: Iterable[str]) -> int:
    """Register literal secret values for format-independent redaction.

    Strings shorter than ``_MIN_KNOWN_SECRET_LEN`` (after strip) and
    non-strings are ignored. Idempotent; returns the number of NEWLY
    registered values. Thread-safe.
    """
    global _known_secret_re
    cleaned = {
        v for v in values
        if isinstance(v, str) and len(v.strip()) >= _MIN_KNOWN_SECRET_LEN
    }
    if not cleaned:
        return 0
    with _known_lock:
        new = cleaned - _known_secret_values
        if not new:
            return 0
        _known_secret_values.update(new)
        # Longest-first so a value containing another registered value
        # redacts as ONE marker instead of leaving a recognizable stub.
        _known_secret_re = re.compile(
            "|".join(
                re.escape(v)
                for v in sorted(_known_secret_values, key=len, reverse=True)
            )
        )
        return len(new)


def register_known_secrets_from_record(record: Any) -> int:
    """Walk a credential record and register its secret-shaped values.

    A string value is registered when its own key (lowercased) contains
    any of ``_KNOWN_SECRET_KEY_HINTS``. Dicts and lists are walked
    recursively so nested shapes (OAuth sub-dicts) are covered. Returns
    the number of newly registered values.
    """
    found: list[str] = []

    def _walk(obj: Any, key_is_secret: bool) -> None:
        if isinstance(obj, dict):
            for k, v in obj.items():
                hit = key_is_secret or (
                    isinstance(k, str)
                    and any(h in k.lower() for h in _KNOWN_SECRET_KEY_HINTS)
                )
                _walk(v, hit)
        elif isinstance(obj, (list, tuple)):
            for v in obj:
                _walk(v, key_is_secret)
        elif key_is_secret and isinstance(obj, str):
            found.append(obj)

    _walk(record, False)
    return register_known_secret_values(found)


def _reset_known_secret_values() -> None:
    """TEST-ONLY: clear the registry so suites don't leak state."""
    global _known_secret_re
    with _known_lock:
        _known_secret_values.clear()
        _known_secret_re = None


# ── Stats ─────────────────────────────────────────────────────────────


@dataclass
class RedactionStats:
    """How many of each kind got redacted in the last ``redact*`` call.

    Useful for tests + debugging — assert that "two emails were
    found" without parsing the redacted output. Loggers use it to
    log "redacted N PII tokens before persisting" at debug level.
    """
    emails: int = 0
    phones: int = 0
    cards: int = 0
    ssns: int = 0
    bearer_tokens: int = 0
    known_values: int = 0
    api_tokens: dict[str, int] = field(default_factory=dict)

    @property
    def total(self) -> int:
        return (
            self.emails + self.phones + self.cards + self.ssns
            + self.bearer_tokens + self.known_values
            + sum(self.api_tokens.values())
        )


# ── Core API ─────────────────────────────────────────────────────────


def _passes_luhn(digits_only: str) -> bool:
    """Standard Luhn checksum — used to filter false-positive credit
    card matches. A 16-digit timestamp doesn't pass Luhn; a real card
    number does."""
    if len(digits_only) < 13:
        return False
    total = 0
    parity = len(digits_only) % 2
    for i, ch in enumerate(digits_only):
        if not ch.isdigit():
            return False
        d = int(ch)
        if (i + 1) % 2 != parity:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def redact(text: str, stats: RedactionStats | None = None) -> str:
    """Return a copy of ``text`` with PII patterns replaced by markers.

    Args:
        text: input string. None / non-str inputs return unchanged
            (callers handle non-string values via ``redact_value``).
        stats: optional RedactionStats instance to accumulate counts
            into. If None, a fresh instance is used internally.

    Returns:
        Redacted string. Original on no matches.
    """
    if not isinstance(text, str):
        return text
    if not text:
        return text
    if stats is None:
        stats = RedactionStats()

    out = text

    # Pass 0 — KNOWN secret values (§9.19). Ground truth beats format:
    # a literal from the CredentialStore is a secret no matter what it
    # looks like, so this pass runs before every pattern pass.
    kre = _known_secret_re
    if kre is not None:
        def _known_sub(m: re.Match) -> str:
            stats.known_values += 1
            return "[REDACTED:known_secret]"
        out = kre.sub(_known_sub, out)

    # Pass 1 — Bearer tokens (highest specificity).
    def _bearer_sub(m: re.Match) -> str:
        stats.bearer_tokens += 1
        return "[REDACTED:bearer_token]"
    out = _RE_BEARER.sub(_bearer_sub, out)

    # Pass 2 — vendor API tokens.
    for kind, pat in _TOKEN_PATTERNS:
        def _tok_sub(m: re.Match, k: str = kind) -> str:
            if not _is_hit(m):
                return m.group(0)
            stats.api_tokens[k] = stats.api_tokens.get(k, 0) + 1
            return f"[REDACTED:{k}]"
        out = pat.sub(_tok_sub, out)

    # Pass 3 — credit cards (Luhn-validated).
    def _card_sub(m: re.Match) -> str:
        digits = re.sub(r"[ -]", "", m.group(0))
        if _passes_luhn(digits):
            stats.cards += 1
            return "[REDACTED:credit_card]"
        return m.group(0)
    out = _RE_CARD_CANDIDATE.sub(_card_sub, out)

    # Pass 4 — SSN.
    def _ssn_sub(m: re.Match) -> str:
        stats.ssns += 1
        return "[REDACTED:ssn]"
    out = _RE_SSN.sub(_ssn_sub, out)

    # Pass 5 — phone (intl + US).
    def _phone_sub(m: re.Match) -> str:
        stats.phones += 1
        return "[REDACTED:phone]"
    out = _RE_PHONE_INTL.sub(_phone_sub, out)
    out = _RE_PHONE_US.sub(_phone_sub, out)

    # Pass 6 — email (last because patterns inside emails could match earlier).
    def _email_sub(m: re.Match) -> str:
        if not _is_hit(m):
            return m.group(0)
        stats.emails += 1
        return "[REDACTED:email]"
    if "@" in out:  # most lines have none, and the pattern stops at every word
        out = _RE_EMAIL.sub(_email_sub, out)

    return out


def find_spans(text: str) -> list[tuple[str, int, int]]:
    """Where ``redact`` would act, without changing anything: ``(kind,
    start, end)`` on the ORIGINAL text, in the same pass order, a later pass
    never claiming characters an earlier one took. Kinds are ``known_secret``,
    ``bearer_token``, the vendor token kinds, ``credit_card`` (Luhn-checked),
    ``ssn``, ``phone`` and ``email``.

    The video privacy review (VID1-16) reads the screen with OCR and asks this
    which words are secrets, so one set of shapes serves logs and screens."""
    if not isinstance(text, str) or not text:
        return []
    taken: list[tuple[str, int, int]] = []

    def free(a: int, b: int) -> bool:
        return all(b <= s0 or a >= e0 for _k, s0, e0 in taken)

    def add(kind: str, pattern: re.Pattern, check: Any = None) -> None:
        for m in _hits(pattern, text):
            if (check is None or check(m)) and free(m.start(), m.end()):
                taken.append((kind, m.start(), m.end()))

    if _known_secret_re is not None:
        add("known_secret", _known_secret_re)
    add("bearer_token", _RE_BEARER)
    for kind, pat in _TOKEN_PATTERNS:
        add(kind, pat)
    add("credit_card", _RE_CARD_CANDIDATE, lambda m: _passes_luhn(re.sub(r"[ -]", "", m.group(0))))
    add("ssn", _RE_SSN)
    add("phone", _RE_PHONE_INTL)
    add("phone", _RE_PHONE_US)
    add("email", _RE_EMAIL)
    return sorted(taken, key=lambda t: t[1])


def redact_value(
    value: Any, stats: RedactionStats | None = None,
) -> Any:
    """Recursively redact arbitrary JSON-shaped values.

    Walks dicts (redacting values, NOT keys — keys classify data),
    lists, tuples (returned as lists). Non-string scalars (int, float,
    bool, None) pass through unchanged.

    Args:
        value: input. Any type accepted; only str / dict / list /
            tuple are walked.
        stats: optional RedactionStats to accumulate counts.

    Returns:
        Redacted copy. Original references are not mutated.
    """
    if isinstance(value, str):
        return redact(value, stats=stats)
    if isinstance(value, dict):
        return {k: redact_value(v, stats=stats) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact_value(v, stats=stats) for v in value]
    return value


# ── Logger-row helper ────────────────────────────────────────────────


@dataclass
class RedactedRow:
    """Pre-redacted row fields ready for persistence.

    Loggers call ``apply_to_logger_row`` with the user-supplied fields
    they capture and persist the resulting RedactedRow. Same shape
    works across DecisionLogger.record / ActivityLogger.log /
    ErrorLogger.log_error.
    """
    message: str = ""
    details: dict | None = None
    traceback: str = ""
    stats: RedactionStats = field(default_factory=RedactionStats)


def apply_to_logger_row(
    *,
    message: str = "",
    details: dict | None = None,
    traceback: str = "",
) -> RedactedRow:
    """Redact every user-supplied field of a logger row.

    Used by DecisionLogger.record (rationale + details), ActivityLogger.log
    (summary + details), and ErrorLogger.log_error (message + traceback
    + context). Single shape across all three so a future redaction
    rule (new pattern, new vendor token, stricter detection) lands in
    ONE module.
    """
    stats = RedactionStats()
    return RedactedRow(
        message=redact(message, stats=stats),
        details=redact_value(details, stats=stats) if details else details,
        traceback=redact(traceback, stats=stats),
        stats=stats,
    )
