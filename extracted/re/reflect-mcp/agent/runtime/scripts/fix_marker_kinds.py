#!/usr/bin/env python3
"""
fix_marker_kinds.py — Fix mismatched @scry.entry kind fields.

Rule: kind must equal the id prefix (e.g. lesson.X -> kind: lesson).

Safe mappings applied:
  lesson.*  kind=pattern  -> kind=lesson
  report.*  kind=internal -> kind=report
  report.*  kind=design   -> kind=report
  report.*  kind=spec     -> kind=report
  code.*    kind=internal -> kind=code
  code.*    kind=design   -> kind=code
  code.*    kind=pattern  -> kind=code
  code.*    kind=spec     -> kind=code
  audit.*   kind=spec     -> kind=audit
  audit.*   kind=internal -> kind=audit
  research.*  kind=design   -> kind=research
  research.*  kind=internal -> kind=research

Skips:
  - Files under agent/projects/ (product repos, treated separately)
  - Files where the prefix is not a registered kind
  - Files that don't exist on disk
"""
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # the code
from agent.lib.roots import instance_root  # noqa: E402

PROJECT_ROOT = instance_root()
SCRY_DB = PROJECT_ROOT / ".scry" / "data" / "project.db"

# Mappings: (id_prefix, wrong_kind) -> correct_kind
FIXABLE = {
    ("lesson",   "pattern"):  "lesson",
    ("report",   "internal"): "report",
    ("report",   "design"):   "report",
    ("report",   "spec"):     "report",
    ("code",     "internal"): "code",
    ("code",     "design"):   "code",
    ("code",     "pattern"):  "code",
    ("code",     "spec"):     "code",
    ("audit",    "spec"):     "audit",
    ("audit",    "internal"): "audit",
    ("research", "design"):   "research",
    ("research", "internal"): "research",
}

# Pattern to match and replace kind within @scry.entry block
# Matches 'kind: <value>' between @scry.entry and @scry.entry.end
ENTRY_BLOCK_RE = re.compile(
    r'(<!--\s*@scry\.entry.*?@scry\.entry\.end\s*-->)',
    re.DOTALL
)
KIND_LINE_RE = re.compile(r'^(kind:\s*)(\S+)\s*$', re.MULTILINE)


def get_mismatched_docs(conn):
    """Return (path, id, current_kind, correct_kind) for fixable mismatches."""
    rows = conn.execute("""
        SELECT current_path, id, kind
        FROM scry__doc
        WHERE current_path IS NOT NULL
          AND id != ''
          AND id NOT LIKE 'PLACEHOLDER%'
          AND instr(id, '.') > 0
    """).fetchall()

    results = []
    for path, doc_id, current_kind in rows:
        prefix = doc_id[:doc_id.index('.')]
        key = (prefix, current_kind)
        if key in FIXABLE:
            results.append((path, doc_id, current_kind, FIXABLE[key]))
    return results


def fix_file(abs_path: Path, correct_kind: str, doc_id: str, dry_run: bool = False) -> bool:
    """Fix the kind field in the @scry.entry block. Returns True if changed."""
    if not abs_path.exists():
        print(f"  SKIP (not found): {abs_path}")
        return False

    try:
        content = abs_path.read_text(encoding="utf-8")
    except Exception as e:
        print(f"  SKIP (read error): {abs_path}: {e}")
        return False

    # Find @scry.entry block(s) and fix the kind field within each
    changed = False

    def replace_kind_in_block(m):
        nonlocal changed
        block = m.group(1)
        # Only fix if this block contains the right ID
        if doc_id not in block:
            return m.group(0)

        def fix_kind_line(km):
            current = km.group(2)
            if current == correct_kind:
                return km.group(0)  # already correct
            new_line = km.group(1) + correct_kind
            return new_line

        new_block, n_subs = KIND_LINE_RE.subn(fix_kind_line, block)
        if n_subs > 0 and new_block != block:
            changed = True
            return new_block
        return m.group(0)

    new_content = ENTRY_BLOCK_RE.sub(replace_kind_in_block, content)

    if changed and not dry_run:
        try:
            abs_path.write_text(new_content, encoding="utf-8")
        except Exception as e:
            print(f"  SKIP (write error): {abs_path}: {e}")
            return False

    return changed


def main():
    dry_run = "--dry-run" in sys.argv

    if not SCRY_DB.exists():
        print(f"ERROR: scry DB not found at {SCRY_DB}")
        sys.exit(1)

    conn = sqlite3.connect(str(SCRY_DB))
    docs = get_mismatched_docs(conn)
    conn.close()

    print(f"Found {len(docs)} fixable mismatches.")
    if dry_run:
        print("DRY RUN — no files will be modified.\n")

    fixed = []
    skipped = []

    for rel_path, doc_id, wrong_kind, correct_kind in docs:
        # Skip product project symlinks
        if rel_path.startswith("agent/projects/"):
            skipped.append((rel_path, f"product-project-skip"))
            continue

        abs_path = PROJECT_ROOT / rel_path
        result = fix_file(abs_path, correct_kind, doc_id, dry_run=dry_run)

        if result:
            fixed.append((rel_path, wrong_kind, correct_kind))
            if dry_run:
                print(f"  WOULD FIX: {rel_path}  ({wrong_kind} -> {correct_kind})")
        else:
            skipped.append((rel_path, "no-change"))

    print(f"\nSummary:")
    print(f"  Fixed:   {len(fixed)}")
    print(f"  Skipped: {len(skipped)}")

    if fixed:
        # Print paths for git add
        print(f"\nModified files for git add:")
        for path, _, _ in fixed:
            print(f"  {path}")

    return 0 if not dry_run else 0


if __name__ == "__main__":
    sys.exit(main())
