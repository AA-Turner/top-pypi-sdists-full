"""Classify error_logs rows as likely-stale / transient / current.

Closes the "another stale row" recurrence (5 historical-error reports
in one session, 2026-05-27). The user has no signal in /logs telling
them which active rows still represent real risks vs. which are
artifacts of bugs that have been fixed since OR transient failures
that already resolved themselves.

Three buckets, ordered by classification specificity:

1. ``likely_stale`` — the traceback's source line is no longer in the
   current code. The error message's distinctive substring (the raise
   text, the assertion message, etc.) used to exist in
   ``service.py:5217`` but doesn't anymore. Strong signal that the
   bug was fixed since the row was written. Auto-resolvable.

2. ``transient`` — the error is structurally classified as retryable
   by the LLM provider's error patterns (``connection``, ``timeout``,
   ``rate limit``, ``503``, etc.). These errors are already handled
   by the retry layer; they reflect provider hiccups, not code bugs.
   The row's appearance in error_logs is the audit trail of the
   transient, not a signal of an unresolved problem. Auto-resolvable.

3. ``current`` — conservative default. Anything that doesn't match the
   above two buckets stays here. The user MUST review these manually
   before resolving; they may still represent active risks.

The classification is a PURE FUNCTION over the row + read-only access
to the current source files. NEVER mutates anything. The caller (route
handler) decides whether to chain into bulk-resolve.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

# Bucket discriminator — closed enum. Adding a fourth bucket is a
# deliberate architectural decision that should touch every consumer
# (route handler, UI, tests, this constant). arch:deterministic —
# classification axes are tied 1:1 to consumer-visible state.
AuditBucket = Literal["likely_stale", "transient", "current"]
_VALID_BUCKETS: tuple[AuditBucket, ...] = (  # arch:deterministic — closed bucket enum
    "likely_stale", "transient", "current",
)


# LLM error patterns that classify a row as transient. ``error_logs``
# stores the rendered ``LLMError.reason`` (the user-facing string from
# ``llm/provider.py::_ERROR_PATTERNS``), NOT the raw provider exception
# text. So our patterns mirror the SIX retryable rendered reasons from
# that table — adding a "Cannot reach the LLM provider" hit here when
# the provider classified the underlying connection error as such, not
# when the raw text contained the word "connection".
#
# If a future _ERROR_PATTERNS row is added with retryable=True, this
# mirror must follow. A sibling regression test
# (``test_provider_retryable_patterns_covered_here``) verifies that
# every rendered reason classified as retryable in provider.py also
# matches at least one pattern here. arch:deterministic — mirrors the
# rendered side of llm/provider.py:_ERROR_PATTERNS retryable rows; raw
# provider text never lands in error_logs.message (only the wrapped
# user-facing reason does).
_RETRYABLE_LLM_PATTERNS: tuple[re.Pattern, ...] = (
    # "Rate limited by the provider — try again in a moment." plus
    # raw "rate limit"/"429"/"too many requests" fall-throughs from
    # provider exceptions whose original text leaks past the wrap.
    re.compile(r"rate.?limit|too many requests|429|rate limited by the provider", re.I),
    # "Request timed out — the provider may be slow or unreachable."
    re.compile(r"timeout|timed out|request timed out", re.I),
    # "Cannot reach the LLM provider — check your network or provider URL."
    re.compile(r"cannot reach the llm provider|connection|connect|unreachable|refused", re.I),
    # "Provider is overloaded — try again shortly."
    re.compile(r"overloaded|capacity|503|provider is overloaded", re.I),
    # "Provider internal error." — user-facing rendering of 500-class
    # responses; the raw "internal server error" pattern is still
    # matched in case the wrap missed.
    re.compile(r"500|internal.?server.?error|provider internal error", re.I),
    # "Provider gateway error." — user-facing rendering of 502.
    re.compile(r"502|bad.?gateway|provider gateway error", re.I),
)


# Bounded reads — we may scan many source files across an audit run;
# tens of MB each would blow memory on a large vault. Bytes cap is
# generous (most source files are <100 KB).
_MAX_SOURCE_FILE_BYTES: int = 2 * 1024 * 1024  # arch:deterministic — per-file read cap

# Minimum substring length to consider distinctive. Single-word
# fragments are too common to be reliable evidence ("error" appears
# in every file). 12 chars is a conservative floor.
_MIN_DISTINCTIVE_SUBSTRING_CHARS: int = 12  # arch:deterministic — distinctiveness threshold


@dataclass(frozen=True)
class ClassifiedRow:
    """A single error_log row + its audit classification.

    Returned as a list from ``audit_rows`` so the caller can iterate
    or partition. Frozen to prevent accidental mutation downstream.
    """

    row_id: int
    fingerprint: str
    bucket: AuditBucket
    reason: str
    evidence: dict[str, Any]


# ── Pure helpers ────────────────────────────────────────────────────


def is_retryable_llm_error(error_type: str, message: str) -> bool:
    """True iff the error matches a structurally-retryable LLM pattern.

    Used to classify a row as ``transient``. Both ``error_type`` and
    ``message`` are inspected — error_type alone is too coarse
    (``LLMError`` covers retryable AND non-retryable), message alone
    misses cases where the wrapping classifier emitted a friendly
    string without the original pattern keywords.
    """
    if not error_type or "llmerror" not in error_type.lower():
        return False
    if not message:
        return False
    return any(pattern.search(message) for pattern in _RETRYABLE_LLM_PATTERNS)


def extract_distinctive_substring(message: str) -> str:
    """Pick a distinctive substring from the error message to grep for
    in the current code. Returns "" when no good candidate exists.

    Strategy:
    1. If the message contains a quoted phrase (single or double),
       return the longest one (these are usually error-message
       literals from raise statements).
    2. Otherwise, return the first sentence (delimited by . / ! / ?)
       provided it's at least ``_MIN_DISTINCTIVE_SUBSTRING_CHARS``.
    3. Otherwise, return the trimmed message if long enough.
    4. Otherwise empty (caller treats as "can't classify").

    The substring is meant for a literal `in` check on source-code
    contents, NOT a regex. We deliberately don't escape regex
    metacharacters since we use `str.__contains__`.
    """
    if not message:
        return ""

    msg = message.strip()
    if not msg:
        return ""

    # Strategy 1: quoted phrase (longest wins)
    quoted: list[str] = []
    for pattern in (r'"([^"]{4,})"', r"'([^']{4,})'"):
        quoted.extend(re.findall(pattern, msg))
    if quoted:
        best = max(quoted, key=len)
        if len(best) >= _MIN_DISTINCTIVE_SUBSTRING_CHARS:
            return best

    # Strategy 2: first sentence
    sentence_end = re.search(r"[.!?](?:\s|$)", msg)
    if sentence_end:
        first = msg[: sentence_end.start()].strip()
        if len(first) >= _MIN_DISTINCTIVE_SUBSTRING_CHARS:
            return first

    # Strategy 3: whole message
    if len(msg) >= _MIN_DISTINCTIVE_SUBSTRING_CHARS:
        return msg

    return ""


def extract_traceback_target(traceback: str) -> tuple[str, int] | None:
    """Parse the LAST `File "...", line N, in ...` frame from a
    Python traceback. That's typically the actual raise site.

    Returns ``(file_path, line_number)`` or ``None`` when no frame
    can be parsed. Never raises.
    """
    if not traceback:
        return None

    # Match Python's standard traceback frame format:
    #   File "<path>", line <N>, in <func>
    # The path may contain colons, spaces, backslashes, etc. We
    # match non-greedily up to the closing quote.
    pattern = re.compile(r'File "([^"]+)", line (\d+), in ', re.MULTILINE)
    matches = pattern.findall(traceback)
    if not matches:
        return None

    # Last frame = innermost = raise site
    file_path, line_str = matches[-1]
    try:
        line_no = int(line_str)
    except ValueError:
        return None
    return file_path, line_no


def file_contains_substring(
    file_path: str, substring: str, *, max_bytes: int = _MAX_SOURCE_FILE_BYTES,
) -> bool | None:
    """True if the current file at ``file_path`` contains ``substring``.

    Returns:
      * ``True`` if the file exists, is readable, and contains the
        substring.
      * ``False`` if the file exists + readable but does NOT contain
        the substring.
      * ``None`` if the file is missing, unreadable, or oversized
        (insufficient evidence to decide — caller treats as
        ``current``, conservative).

    Pure read; never raises.
    """
    if not file_path or not substring:
        return None

    path = Path(file_path)
    try:
        if not path.is_file():
            return None
        size = path.stat().st_size
        if size > max_bytes:
            return None
        text = path.read_text(encoding="utf-8", errors="replace")
    except (OSError, ValueError):
        return None

    return substring in text


# ── Main classifier ────────────────────────────────────────────────


def classify_row(row: dict[str, Any]) -> ClassifiedRow:
    """Pure-function classifier — given an error_logs row dict,
    return its audit classification.

    Inputs: row dict with at least ``id``, ``fingerprint``,
    ``error_type``, ``message``, ``traceback`` keys. Missing fields
    are tolerated; classification degrades to ``current``
    conservatively (the row STAYS in the user's review queue).

    Classification order (most-specific first):
    1. Transient retryable LLM error → ``transient``
    2. Traceback's raise-site substring no longer in current code
       → ``likely_stale``
    3. Everything else → ``current``

    Order matters: a row that's BOTH a retryable LLM error AND has a
    stale traceback (because the raise was rewritten) gets the
    ``transient`` classification — the retry layer handled it; the
    code-shift is secondary evidence.
    """
    row_id = int(row.get("id", 0))
    fingerprint = str(row.get("fingerprint", ""))
    error_type = str(row.get("error_type", ""))
    message = str(row.get("message", ""))
    traceback = str(row.get("traceback", ""))

    # Bucket 1: transient
    if is_retryable_llm_error(error_type, message):
        return ClassifiedRow(
            row_id=row_id,
            fingerprint=fingerprint,
            bucket="transient",
            reason="retryable_llm_error",
            evidence={
                "error_type": error_type,
                "message_preview": message[:200],
            },
        )

    # Bucket 2: likely_stale
    target = extract_traceback_target(traceback)
    distinctive = extract_distinctive_substring(message)

    if target is None:
        # No traceback frame to anchor on — can't prove stale
        return ClassifiedRow(
            row_id=row_id,
            fingerprint=fingerprint,
            bucket="current",
            reason="no_traceback_frame",
            evidence={"has_traceback": bool(traceback)},
        )

    file_path, line_no = target

    if not distinctive:
        # Message too short / no distinctive substring — can't prove
        # the raise text still exists in code, so default to current
        return ClassifiedRow(
            row_id=row_id,
            fingerprint=fingerprint,
            bucket="current",
            reason="no_distinctive_substring",
            evidence={
                "file": file_path,
                "line": line_no,
                "message_length": len(message),
            },
        )

    contains = file_contains_substring(file_path, distinctive)

    if contains is None:
        # File missing / unreadable / oversized. File-missing is
        # actually strong stale evidence (the module is gone), but
        # the other two cases are ambiguous. Be conservative.
        path_exists = Path(file_path).exists() if file_path else False
        if not path_exists and file_path:
            return ClassifiedRow(
                row_id=row_id,
                fingerprint=fingerprint,
                bucket="likely_stale",
                reason="source_file_missing",
                evidence={
                    "file": file_path,
                    "expected_substring": distinctive[:200],
                },
            )
        # File exists but couldn't read / too big — conservative
        return ClassifiedRow(
            row_id=row_id,
            fingerprint=fingerprint,
            bucket="current",
            reason="file_unreadable_or_too_large",
            evidence={"file": file_path},
        )

    if contains is False:
        return ClassifiedRow(
            row_id=row_id,
            fingerprint=fingerprint,
            bucket="likely_stale",
            reason="code_no_longer_contains_error_substring",
            evidence={
                "file": file_path,
                "line": line_no,
                "expected_substring": distinctive[:200],
            },
        )

    # contains is True — code STILL produces this error message
    return ClassifiedRow(
        row_id=row_id,
        fingerprint=fingerprint,
        bucket="current",
        reason="code_still_contains_error_substring",
        evidence={
            "file": file_path,
            "line": line_no,
            "matched_substring": distinctive[:200],
        },
    )


def audit_rows(rows: list[dict[str, Any]]) -> list[ClassifiedRow]:
    """Classify every row. Pure function — no I/O beyond the per-row
    classifier's file reads. Safe to call on hundreds of rows; each
    file read is bounded.
    """
    return [classify_row(r) for r in rows]


def partition_by_bucket(
    classified: list[ClassifiedRow],
) -> dict[AuditBucket, list[ClassifiedRow]]:
    """Group classified rows by bucket. Returns a dict with all
    three buckets present (possibly empty lists) so callers don't
    need to handle missing keys.
    """
    out: dict[AuditBucket, list[ClassifiedRow]] = {
        bucket: [] for bucket in _VALID_BUCKETS
    }
    for row in classified:
        out[row.bucket].append(row)
    return out


def classified_to_dict(row: ClassifiedRow) -> dict[str, Any]:
    """Serialize a ClassifiedRow for JSON API responses."""
    return {
        "row_id": row.row_id,
        "fingerprint": row.fingerprint,
        "bucket": row.bucket,
        "reason": row.reason,
        "evidence": row.evidence,
    }
