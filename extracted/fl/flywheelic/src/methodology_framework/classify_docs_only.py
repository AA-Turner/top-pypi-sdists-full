"""Fail-closed docs-only classification of a changed-file list.

Lifted from control-tower's `changes` job (`ci-docs-only-fast-path`, 2026-07-26)
so every adopter inherits the pattern instead of re-deriving it. The loop
generates docs-only PRs by design; heavy CI lanes gated on this classifier's
output **skip** rather than being filtered away, which GitHub treats as
satisfying required checks (unlike `paths-ignore` or `[skip ci]`, which leave
required checks permanently "Expected").

The whole contract is **fail-closed**: `code` is true unless every changed file
provably matches a caller-supplied docs glob. An empty glob set, an empty
changed-file list, an unparseable input, or any error classifies as code, so a
misconfiguration over-runs CI rather than silently skipping real tests.

A path that is absolute or carries a ``..`` segment is always code: it cannot be
reasoned about safely against repo-relative globs (``docs/stories/../../src/x.py``
would otherwise match ``docs/stories/**``).

Glob semantics are deliberately narrower than :mod:`fnmatch`: ``*`` matches
within a single path segment, ``**`` matches across separators. `docs/*` therefore
matches `docs/a.md` but not `docs/stories/a.md`, so widening a glob is always an
explicit act. Paths are normalized by **prefix** strip of a leading ``./`` — never
by ``lstrip("./")``, which is a character strip that eats leading dots of names
like `.github/...` (the L8 lesson).
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Iterable, Sequence

__all__ = [
    "classify_is_code",
    "compile_docs_globs",
    "is_suspicious_path",
    "main",
    "matches_any_glob",
    "normalize_path",
    "parse_docs_globs",
]


def normalize_path(path: str) -> str:
    """Return ``path`` with surrounding whitespace and a leading ``./`` removed.

    Prefix strip, not character strip: `.github/workflows/ci.yml` keeps its
    leading dot, and `./docs/a.md` becomes `docs/a.md`.
    """
    normalized = path.strip()
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized


def is_suspicious_path(path: str) -> bool:
    """True when ``path`` cannot be judged safely against repo-relative globs."""
    normalized = normalize_path(path)
    return normalized.startswith("/") or ".." in normalized.split("/")


def parse_docs_globs(raw: str) -> tuple[str, ...]:
    """Split a newline- or comma-separated glob input into normalized globs.

    Blank entries are dropped. An input with no usable glob yields an empty
    tuple, which classifies every diff as code.
    """
    globs: list[str] = []
    for line in raw.replace(",", "\n").splitlines():
        glob = normalize_path(line)
        if glob:
            globs.append(glob)
    return tuple(globs)


def _glob_to_regex(glob: str) -> str:
    """Translate one path glob to a regex source string.

    ``**`` crosses path separators, ``*`` and ``?`` do not, and everything else is
    matched literally. A trailing ``/**`` also matches the directory itself.
    """
    parts: list[str] = []
    index = 0
    length = len(glob)
    while index < length:
        char = glob[index]
        if char == "*":
            if glob.startswith("**", index):
                index += 2
                if glob.startswith("/", index) and parts and parts[-1] == "/":
                    # `a/**/b` must also match `a/b`.
                    parts[-1] = "/(?:.*/)?"
                    index += 1
                else:
                    parts.append(".*")
                continue
            parts.append("[^/]*")
        elif char == "?":
            parts.append("[^/]")
        else:
            parts.append(re.escape(char))
        index += 1
    pattern = "".join(parts)
    if glob.endswith("/**"):
        # `docs/**` matches `docs/a.md` and, defensively, the bare `docs` entry.
        pattern = f"(?:{pattern}|{re.escape(glob[:-3])})"
    return pattern


def compile_docs_globs(globs: Sequence[str]) -> tuple[re.Pattern[str], ...]:
    """Compile ``globs`` into fully anchored path patterns."""
    return tuple(re.compile(f"(?s:{_glob_to_regex(glob)})\\Z") for glob in globs)


def matches_any_glob(path: str, patterns: Sequence[re.Pattern[str]]) -> bool:
    """True when ``path`` matches at least one compiled glob pattern."""
    normalized = normalize_path(path)
    return any(pattern.match(normalized) for pattern in patterns)


def classify_is_code(changed_files: Iterable[str], docs_globs: Sequence[str]) -> bool:
    """Return True when the diff must be treated as code (heavy lanes run).

    False — the only skip-eligible answer — requires a non-empty glob set, a
    non-empty changed-file list, and every changed file matching some glob.
    """
    if not docs_globs:
        return True
    paths = [normalize_path(path) for path in changed_files]
    paths = [path for path in paths if path]
    if not paths:
        return True
    if any(is_suspicious_path(path) for path in paths):
        return True
    patterns = compile_docs_globs(docs_globs)
    return not all(matches_any_glob(path, patterns) for path in paths)


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point: print ``code=true`` or ``code=false``.

    The changed-file list arrives on **stdin**, one path per line — the caller
    already holds the diff, so no caller-controlled path is ever opened here.

    Always exits 0 — every failure mode prints ``code=true`` so a caller can
    consume stdout without also having to interpret an exit status. The reusable
    workflow's shell additionally pre-seeds ``code=true`` before invoking this.
    """
    parser = argparse.ArgumentParser(
        description="Classify a changed-file list (read from stdin) as docs-only.",
    )
    parser.add_argument(
        "--docs-globs",
        default="",
        help="Newline- or comma-separated docs path globs. Empty => everything is code.",
    )
    args = parser.parse_args(argv)

    try:
        changed_files = sys.stdin.read().splitlines()
        is_code = classify_is_code(changed_files, parse_docs_globs(args.docs_globs))
    except Exception as exc:  # noqa: BLE001 — fail closed on any error
        print(f"classification failed, treating diff as code: {exc}", file=sys.stderr)
        is_code = True
    print(f"code={'true' if is_code else 'false'}")
    return 0


if __name__ == "__main__":  # pragma: no cover - CLI entry point
    raise SystemExit(main())
