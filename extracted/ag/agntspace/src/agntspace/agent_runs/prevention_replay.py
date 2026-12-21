"""Independently replay historical controls using the portable runner and Git blobs."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from . import prevention_runtime as rt


def replay(catalog: dict) -> list[dict]:
    """Test normal path selection and replace one current file at a time with its parent."""
    rt.validate_origin(catalog)
    rules = catalog["rules"]
    controls = [r for r in rules if r["kind"] == "regression"]
    if not controls or len({r["id"] for r in rules}) != len(rules):
        raise ValueError("Expected unique rule IDs and at least one regression")
    current = catalog["revision"]
    revisions = {current}
    for r in controls:
        revisions.update((r["proof"]["before"], r["proof"]["fixed"]))
    if not all(re.fullmatch("[0-9a-f]{40}", rev) for rev in revisions):
        raise ValueError("Expected full commit IDs")
    lifecycle = rt.lifecycle_index(catalog, current, verify=False)
    report = []
    for rule in controls:
        uid = rule["id"]
        before, fixed = (rule["proof"][k] for k in ("before", "fixed"))
        parents = rt.git("show", "-s", "--format=%P", fixed).decode().split()
        if before not in parents:
            raise ValueError("Expected a direct parent for " + uid)
        cases = rule["cases"]
        paths = {c[k] for c in cases for k in ("path", "moved_to") if k in c}
        if not cases or not all(rt.valid_path(p) for p in paths):
            raise ValueError("Missing or invalid case paths for " + uid)
        snapshots = {}
        for rev in (before, fixed, current):
            # Read blobs individually rather than reusing certification's batch reader.
            files = {}
            for path in sorted(paths):
                if rt.git("ls-tree", "-z", rev, "--", ":(literal)" + path):
                    files[path] = (
                        rt.git("cat-file", "blob", rev + ":" + path)
                        .decode("utf-8", "replace")
                        .strip()
                    )
            snapshots[rev] = files
        results = []
        for case in cases:
            targets = {case[k] for k in ("path", "moved_to") if k in case}
            selected = all(
                rule in rt.select_rules(rules, lifecycle, {p}, "", False) for p in targets
            )
            statuses = [
                rt.regression_result(case, snapshots[rev])[0] for rev in (before, fixed, current)
            ]
            reverted = dict(snapshots[current])
            for path in targets:
                if path in snapshots[before]:
                    reverted[path] = snapshots[before][path]
                else:
                    reverted.pop(path, None)
            finding = rt.evaluate(rule, targets, "", current, reverted, {})
            blocked = bool(finding and finding["status"] == "blocked")
            results.append(
                dict(
                    path=case["path"],
                    statuses=statuses,
                    selected=selected,
                    reverted_blocked=blocked,
                    passed=selected and blocked and statuses == ["blocked", "passed", "passed"],
                )
            )
        report.append(
            dict(
                id=uid,
                before=before,
                fixed=fixed,
                current=current,
                contract=rt.digest(cases),
                cases=results,
                passed=all(row["passed"] for row in results),
            )
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    args = parser.parse_args()
    report = replay(json.loads(args.catalog.read_text(encoding="utf-8")))
    print(json.dumps(report, indent=2))
    return int(any(not row["passed"] for row in report))


if __name__ == "__main__":
    raise SystemExit(main())
