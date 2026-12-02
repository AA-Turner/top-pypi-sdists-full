"""Path security primitives — one module, one set of rules.

Phase B (2026-05-04 night-20) — refactor of 8+ scattered
``Path.resolve().relative_to(root)`` checks across route handlers,
the vault writer, and adapter modules. Per the scale-architecture.md
P0 lever #10: "One module, one set of rules, CI-enforceable."

The motivating failure mode: every check did roughly the same thing
slightly differently. Some raised HTTPException 403, some 400; some
returned a fallback value; some silently skipped in a loop. Subtle
differences in resolve-order (resolve-then-relative_to vs
relative_to-then-resolve) created different behavior on symlinks,
case-collapsed paths, and `..`-segment inputs. Two consequences:

  1. Cross-site bug fixes are 10× harder — fix one site, miss seven.
  2. Symlink-based escape vectors land in one site's pattern but not
     another's. The single most-easily-overlooked attack surface in
     the codebase BEFORE this module shipped.

This module is the canonical home for path-confinement primitives:

  * ``PathEscape`` — exception type raised by every confine helper.
    Subclass of ``ValueError`` for back-compat with code paths that
    catch ``ValueError``.
  * ``confine(candidate, root, *, allow_root_itself=True)`` — resolves
    ``candidate``, verifies it stays inside ``root``, returns the
    resolved path. Raises ``PathEscape`` on any traversal attempt.
  * ``is_inside(candidate, root, *, allow_root_itself=True)`` — boolean
    variant. Convenience for callers that want to make a decision
    inline rather than raise.
  * ``safe_join(root, *parts)`` — concatenate components onto ``root``
    and confine the result. ``parts`` get joined with ``/`` so
    ``safe_join(root, "a", "b/c")`` → ``root/a/b/c``. Stripping
    leading slashes prevents the absolute-segment override bug
    (``Path("/etc") / "/passwd"`` returns ``/passwd``).

All helpers resolve symlinks via ``Path.resolve()`` before comparing.
This means a symlink inside ``root`` that points OUTSIDE will be
caught and raise — the desired semantic for an attack-surface audit.
A symlink that points to another location WITHIN root is allowed.

Why ``allow_root_itself=True`` is the default: the most common shape
is "candidate must be inside root" where the root directory itself
is a legitimate target (e.g. listing root's children). Set to False
when the candidate must be a strict sub-path of root.

Companion HTTP helpers:

  * ``confine_or_403(candidate, root, *, detail="Access denied")``
  * ``confine_or_400(candidate, root, *, detail="Path escapes root")``
  * ``safe_join_or_403(root, *parts, detail="...")``
  * ``safe_join_or_400(root, *parts, detail="...")``

Both raise ``HTTPException`` directly so route handlers can use them
inline. Keep imports lazy — this module also serves non-route call
sites (vault writer, adapters) that don't have FastAPI loaded.

CI invariant: ``tests/arch/test_path_security_unified.py`` (added in
the same session) AST-walks ``server/src/agntspace/`` and FAILS the
build if any file outside ``infra/path_security.py`` invokes the
old pattern ``X.resolve().relative_to(Y)`` directly. Allowlist
exists for documented exceptions (test fixtures, code we don't own).
"""

from __future__ import annotations

import posixpath
from pathlib import Path
from typing import Any


class PathEscape(ValueError):
    """Raised when a candidate path escapes its declared root.

    Subclass of ``ValueError`` for back-compat: legacy ``except
    ValueError:`` blocks still match. New code should prefer
    ``except PathEscape:`` to avoid catching unrelated errors.
    """


def normalize_for_match(p: Any) -> str:
    """Lexically canonicalize a slash-path so PREFIX MATCHING can't be dodged.

    Collapses ``.`` / ``..`` / duplicate-slash segments and normalizes
    separators to ``/``. Purely lexical: touches no filesystem, follows
    no symlinks, and never raises.

    **This is NOT a security boundary — do not use it as one.** It cannot
    see symlinks, so a lexically-innocent path can still point anywhere.
    ``confine()`` is the confinement check; this exists solely so
    prefix-based *classifiers* see the same canonical string an attacker's
    ``..`` was trying to hide from them.

    Motivating bug (2026-07-15): both contract classifiers — the middleware's
    ``_find_action`` and the vault route's ``_contract_action_for_vault_path``
    — matched with ``startswith`` on the raw path. So::

        system/identity/SOUL.md              -> modify_soul       (correct)
        system/identity/../identity/SOUL.md  -> modify_vault_file (DOWNGRADE)
        system/identity/./SOUL.md            -> modify_vault_file (DOWNGRADE)
        system//identity/SOUL.md             -> modify_vault_file (DOWNGRADE)

    Each still wrote SOUL.md — under a weaker action. The CONTRACT.md
    variant is worse: it lets the contract itself be modified under
    ``modify_vault_file``, which is a governance bypass (Rule 3). Note the
    two classifiers stayed *consistent with each other*, so no
    ContractBypassError fired — the downgrade was silent.

    Both classifiers MUST route through this one helper. If they normalize
    differently they disagree, and disagreement is what the runtime guard
    turns into ContractBypassError.

    Leading-slash handling is deliberate: ``posixpath.normpath`` preserves
    exactly two leading slashes (POSIX 4.13), so ``//api/contract`` would
    survive as ``//api/contract`` and dodge a ``/api/contract`` prefix. We
    collapse leading slashes to at most one before normalizing.
    """
    s = str(p).replace("\\", "/")
    if not s:
        return ""
    had_lead = s.startswith("/")
    # Collapse leading slashes FIRST — normpath would preserve exactly two.
    s = "/" + s.lstrip("/") if had_lead else s.lstrip("/")
    out = posixpath.normpath(s)
    # normpath("") and normpath(".") both give "." — meaningless for matching.
    if out == ".":
        return "/" if had_lead else ""
    return out


def contract_action_for_vault_path(file_path: str) -> str:
    """Return the strongest contract action required to mutate a vault path."""
    normalized = normalize_for_match(file_path).lstrip("/")
    if normalized.startswith("system/identity/SOUL"):
        return "modify_soul"
    if normalized.startswith("system/identity/CONTRACT"):
        return "modify_contract"
    return "modify_vault_file"


def confine(
    candidate: Any,
    root: Any,
    *,
    allow_root_itself: bool = True,
    root_is_resolved: bool = False,
) -> Path:
    """Resolve ``candidate`` and verify it stays inside ``root``.

    Returns the **resolved** candidate (symlinks followed, ``..``
    segments collapsed). Raises ``PathEscape`` on any traversal
    attempt.

    Args:
        candidate: path to verify. Accepted types: ``str``,
            ``os.PathLike``, ``Path``. Coerced to ``Path``.
        root: the directory the candidate must stay within.
        allow_root_itself: when True (default), ``candidate == root``
            is permitted. When False, the candidate must be a strict
            sub-path of root.
        root_is_resolved: ``root`` is already ``Path.resolve()``-d, so
            it is not resolved again. The CANDIDATE is always resolved:
            that is the check. On Windows a resolve opens a file handle
            (about 0.5 ms), and resolving an unchanging root on every
            call was two-thirds of this function's cost (2026-10-03).

    Raises:
        PathEscape: candidate resolves outside root, OR its resolution
            failed (broken symlink loop, missing parent on Windows, etc).
    """
    cand_path = Path(candidate)
    root_path = Path(root)
    try:
        cand_resolved = cand_path.resolve()
        root_resolved = root_path if root_is_resolved else root_path.resolve()
    except (OSError, RuntimeError, ValueError) as exc:
        # OSError on broken symlinks + missing parents; RuntimeError on
        # infinite symlink loops in some Python versions.
        #
        # ValueError is the CROSS-PLATFORM one and it is not optional:
        # an embedded null byte raises OSError on Windows but
        # `ValueError: embedded null character` from lstat() on POSIX.
        # Catching only (OSError, RuntimeError) therefore passes on
        # Windows and lets a raw ValueError escape on Linux/macOS —
        # which breaks `is_inside`'s documented never-raises contract
        # and, worse, turns `if not is_inside(x): reject()` into an
        # exception that skips the reject branch entirely. Caught by the
        # CI matrix, not by local Windows runs (2026-07-15).
        #
        # Safe despite PathEscape subclassing ValueError: this `try`
        # wraps only the resolve() calls, which never raise PathEscape.
        # All three mean "we cannot establish where this path points" —
        # which is exactly when confinement must refuse.
        raise PathEscape(
            f"Failed to resolve {cand_path!r} or {root_path!r}: {exc}"
        ) from exc

    if cand_resolved == root_resolved:
        if allow_root_itself:
            return cand_resolved
        raise PathEscape(
            f"{cand_path!r} resolves to root {root_path!r}, "
            "but allow_root_itself=False",
        )

    try:
        cand_resolved.relative_to(root_resolved)
    except ValueError as exc:
        raise PathEscape(
            f"{cand_path!r} (resolved: {cand_resolved!r}) escapes "
            f"{root_path!r} (resolved: {root_resolved!r})",
        ) from exc

    return cand_resolved


def safe_filename(name: Any) -> str:
    """Validate a user-/LLM-supplied string that is about to become a filename.

    A "filename" that reaches ``some_dir / name`` must be a BARE name — no
    path separator, no ``..`` segment, no NUL. Without this, a value like
    ``../../agntspace/system/identity/CONTRACT.md`` turns a "drop a file in
    this inbox" write into an arbitrary vault write (measured 2026-09-25:
    ``add-source`` and ``output/ingest`` both overwrote / read files outside
    their target dir). ``safe_join`` confines the RESULT of a join; this
    refuses the traversal BEFORE the join, which is clearer at the call site
    and keeps the file where the caller promised it would go.

    Returns the stripped name. Raises ``PathEscape`` on anything that is not a
    bare name. Callers own the empty case — pass a slugified default in when
    the field is optional, then validate that (a slug is always safe).
    """
    s = str(name or "").strip()
    if not s or s in (".", ".."):
        raise PathEscape(f"empty or dot-only filename: {name!r}")
    if "/" in s or "\\" in s or "\x00" in s:
        raise PathEscape(f"filename contains a path separator: {name!r}")
    if ".." in Path(s).parts:
        raise PathEscape(f"filename contains a parent reference: {name!r}")
    return s


def is_inside(
    candidate: Any,
    root: Any,
    *,
    allow_root_itself: bool = True,
) -> bool:
    """Boolean variant of ``confine``.

    Returns True when candidate resolves inside root, False otherwise.
    Never raises.
    """
    try:
        confine(candidate, root, allow_root_itself=allow_root_itself)
        return True
    except PathEscape:
        return False


def safe_join(
    root: Any,
    *parts: str | Any,
    allow_root_itself: bool = True,
) -> Path:
    """Join ``parts`` onto ``root`` and confine the result.

    Stripping rules applied to each part:
      * Backslashes normalized to forward slashes (Windows-friendly).
      * Leading slashes stripped (prevents the absolute-segment
        override bug where ``Path("/etc") / "/passwd"`` returns just
        ``/passwd``).
      * Each ``part`` may itself contain ``/`` — the join is recursive.

    Returns:
        The resolved joined path, confirmed inside root.

    Raises:
        PathEscape: the joined path escapes root (e.g. one of the
            parts contained ``..`` segments that escape).

    Note: ``parts`` of ``None``, empty strings, and ``"."`` are
    silently dropped. Callers that need to detect those should
    validate explicitly upstream.
    """
    root_path = Path(root)
    cand = root_path
    for raw in parts:
        if raw is None:
            continue
        s = str(raw).replace("\\", "/").strip("/")
        if not s or s == ".":
            continue
        cand = cand / s
    return confine(cand, root_path, allow_root_itself=allow_root_itself)


# ── HTTP helpers ─────────────────────────────────────────────────────
#
# Lazy import of FastAPI's HTTPException so this module also works in
# non-route contexts (vault writer, adapters, tests).


def confine_or_403(
    candidate: Any,
    root: Any,
    *,
    allow_root_itself: bool = True,
    detail: str = "Access denied",
) -> Path:
    """``confine`` that raises HTTP 403 instead of ``PathEscape``.

    Use in route handlers where the user-facing semantic is "you
    don't have permission to access this path". 403 (vs 400) signals
    the request is well-formed but blocked by policy.
    """
    try:
        return confine(candidate, root, allow_root_itself=allow_root_itself)
    except PathEscape as exc:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail=detail) from exc


def confine_or_400(
    candidate: Any,
    root: Any,
    *,
    allow_root_itself: bool = True,
    detail: str = "Path escapes root",
) -> Path:
    """``confine`` that raises HTTP 400 instead of ``PathEscape``.

    Use when the request is malformed (user supplied a path that's
    syntactically out-of-bounds). 400 (vs 403) signals "your request
    was bad" rather than "your access was denied".
    """
    try:
        return confine(candidate, root, allow_root_itself=allow_root_itself)
    except PathEscape as exc:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=detail) from exc


def safe_join_or_403(
    root: Any,
    *parts: str | Any,
    allow_root_itself: bool = True,
    detail: str = "Access denied",
) -> Path:
    """``safe_join`` that raises HTTP 403 instead of ``PathEscape``."""
    try:
        return safe_join(
            root, *parts, allow_root_itself=allow_root_itself,
        )
    except PathEscape as exc:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail=detail) from exc


def safe_join_or_400(
    root: Any,
    *parts: str | Any,
    allow_root_itself: bool = True,
    detail: str = "Path escapes root",
) -> Path:
    """``safe_join`` that raises HTTP 400 instead of ``PathEscape``."""
    try:
        return safe_join(
            root, *parts, allow_root_itself=allow_root_itself,
        )
    except PathEscape as exc:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=detail) from exc
