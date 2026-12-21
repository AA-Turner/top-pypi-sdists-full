"""Create local review artifacts only. Never apply or publish them."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path


def add_file(path: str, content: str) -> str:
    lines = content.splitlines()
    return (
        f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n"
        f"@@ -0,0 +1,{len(lines)} @@\n" + "".join("+" + line + "\n" for line in lines)
    )


def recovery_patch(data: dict, touched: list[str]) -> str:
    """Only contiguous, bounded edits from the overlapping source files, without renames."""
    patches = []
    for change in data.get("files", []):
        path = change["filename"]
        text = change.get("patch") or ""
        if (
            path not in touched
            or change.get("status") != "modified"
            or len(text) > 16000
            or not re.fullmatch(
                r"[a-zA-Z0-9_][a-zA-Z0-9_.\-/]*\.(?:py|js|ts|tsx|jsx|go|rs|cs|java|css)", path
            )
            or ".." in path
            or not text.startswith("@@ ")
            or "\r" in text
            or any(not line.startswith(("+", "-", " ", "@@ ", "\\ ")) for line in text.splitlines())
            or re.search(r"(?i)secret|private key|password|api[_-]?key|token", text)
        ):
            continue
        patches.append(
            f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n{text.rstrip(chr(10))}\n"
        )
        if len(patches) == 3:
            break
    return "".join(patches)


def generate(case: str, lesson: dict, replay: dict) -> dict:
    key = case[:12]
    name = f"agntspace_{key}"
    path = f".github/learning/{name}.py"
    guard = f'''"""Regression guard for {lesson["category"]}. Run without arguments to self-test."""
from fnmatch import fnmatchcase
import subprocess
import sys
import unittest

TRIGGER = {lesson["trigger"]!r}
COMPANION = {lesson["required"]!r}


def passes(paths, trigger=TRIGGER, required=COMPANION):
    hits = {{p for p in paths if fnmatchcase(p, trigger)}}
    matches = {{p for p in paths if fnmatchcase(p, required)}}
    return not hits or bool(matches and len(hits | matches) >= 2)


class Regression(unittest.TestCase):
    def test_requires_distinct_companion(self):
        self.assertFalse(passes(["src/a"], "src/*", "tests/*"))
        self.assertFalse(passes(["src/a"], "src/*", "src/a"))
        self.assertTrue(passes(["src/a", "tests/b"], "src/*", "tests/*"))
        self.assertTrue(passes(["docs/a"], "src/*", "tests/*"))

    def test_observed_changes(self):
        cases = {replay.get("fixtures", [])!r}
        for paths, expected in cases:
            self.assertEqual(passes(paths), expected)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        unittest.main()
    else:
        changes = subprocess.check_output(["git", "diff", "--no-renames", "--diff-filter=AM",
                                           "--name-only", "-z", sys.argv[1] + "..." + sys.argv[2], "--"])
        if not passes([p.decode() for p in changes.split(b"\\0") if p]):
            sys.exit("Required companion change missing: " + COMPANION)
'''
    workflow = f"""name: Learning guard {key}
on: [pull_request]
permissions:
  contents: read
jobs:
  guard:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          persist-credentials: false
      - run: python3 -I {path}
      - name: Check companion changes
        env:
          BASE: ${{{{ github.event.pull_request.base.sha }}}}
          HEAD: ${{{{ github.event.pull_request.head.sha }}}}
        run: python3 -I {path} "$BASE" "$HEAD"
"""
    patch = add_file(path, guard) + add_file(f".github/workflows/{name}.yml", workflow)
    return {
        "guard_patch": patch,
        "draft": f"""# Add regression coverage for {lesson["category"]}

## Cause under review

{lesson["cause"]}

## Proposed change

{lesson["rule"]}

Require `{lesson["required"]}` when `{lesson["trigger"]}` changes.
Review any candidate recovery edits separately against the current branch.

## Evidence

Historical failures flagged: {replay["caught"]}/{replay["failures"]}.
Passing changes flagged: {replay["false_alerts"]}/{replay["controls"]}.

## Verification

- [ ] Inspect each change and the observed failure.
- [ ] Run `python -I {path}` and the affected project tests.
- [ ] Confirm the guard fails before the fix and passes afterward.
""",
    }


def export(folder: Path, bundle: dict) -> dict:
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "draft.md").write_text(bundle["draft"], encoding="utf-8")
    checks = {}
    for key in ("guard", "recovery"):
        patch = bundle.get(key + "_patch")
        if not patch:
            continue
        target = folder / f"{key}.patch"
        target.write_bytes(patch.encode())
        result = subprocess.run(
            ["git", "apply", "--check", "--", str(target.resolve())],
            timeout=20,
            capture_output=True,
            check=False,
        )
        checks[key] = "applies" if result.returncode == 0 else "manual review required"
    (folder / "validation.json").write_text(json.dumps(checks), encoding="utf-8")
    return checks
