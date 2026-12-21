"""Verify proposed regression contracts against local historical Git objects."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .prevention_runtime import check_regressions, digest, git, origin, read_files, valid_path


def certify(catalog: dict, proposals: list[dict]) -> tuple[dict, list[dict]]:
    """Only promote cases that distinguish the parent from the fix and still pass today."""
    body = {k: v for k, v in catalog.items() if k != "checksum"}
    if (
        body.get("format") not in (1, 2)
        or digest(body) != catalog["checksum"]
        or origin() not in {x.casefold() for x in [catalog["repo"], *catalog.get("aliases", [])]}
    ):
        raise ValueError("Invalid catalog or repository")
    body = json.loads(json.dumps(body))
    rules = {r["id"]: r for r in body["rules"]}
    paths = set()
    revisions = {catalog["revision"]}
    for item in proposals:
        for field in ("before", "fixed"):
            revisions.add(item[field])
        paths.update(c["path"] for c in item["cases"])
        paths.update(c["moved_to"] for c in item["cases"] if c.get("moved_to"))
    if not all(re.fullmatch(r"[a-f0-9]{40}", s) for s in revisions) or not all(
        valid_path(p) for p in paths
    ):
        raise ValueError("Expected full commit IDs and tracked relative paths")
    parents = {
        row[0]: row[1:]
        for line in git("show", "-s", "--format=%H %P", *sorted(revisions)).decode().splitlines()
        if (row := line.split())
    }
    snapshots = {rev: read_files(rev, paths) for rev in revisions}
    report = []
    for item in proposals:
        before, fixed = item["before"], item["fixed"]
        uid = item["id"]
        if before not in parents.get(fixed, []):
            raise ValueError("Expected a direct parent and fix")
        existing = rules.get(uid)
        if existing and existing["kind"] != "review":
            raise ValueError("Only unconverted review rules may be promoted")
        if not existing and not uid.startswith("INC-"):
            raise ValueError("Unknown lesson")
        triples = []
        for case in item["cases"]:
            triples.append(
                [
                    check_regressions([case], snapshots[r])[0]
                    for r in (before, fixed, catalog["revision"])
                ]
            )
        accepted = bool(triples) and all(t == ["blocked", "passed", "passed"] for t in triples)
        report.append(
            dict(
                id=uid,
                before=before,
                fixed=fixed,
                accepted=accepted,
                results=triples,
                contract=digest(item["cases"]),
                description=item["description"],
            )
        )
        if not accepted:
            continue
        if not existing:
            existing = dict(
                id=uid,
                source=dict(repo=body["repo"], path=item["cases"][0]["path"], revision=fixed),
                scope=[],
                terms=[],
                title=item["description"],
                instruction=item["description"],
            )
            rules[uid] = existing
            body["rules"].append(existing)
        existing.update(
            kind="regression",
            basis="historical pair",
            cases=item["cases"],
            scope=sorted(
                set(existing["scope"])
                | {c["path"] for c in item["cases"]}
                | {c["moved_to"] for c in item["cases"] if c.get("moved_to")}
            ),
            guards=[],
            proof=dict(before=before, fixed=fixed),
            contract=item["description"],
        )
    body["format"] = 2
    return {**body, "checksum": digest(body)}, report


def main():
    """Run in the target checkout with a private catalog and reviewed proposal file."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("proposals", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    updated, report = certify(
        json.loads(args.catalog.read_text(encoding="utf-8")),
        json.loads(args.proposals.read_text(encoding="utf-8")),
    )
    args.destination.mkdir(parents=True, exist_ok=True)
    for name, value in (("catalog", updated), ("verification", report)):
        with (args.destination / (name + ".json")).open("x", encoding="utf-8") as file:
            json.dump(value, file, indent=2)


if __name__ == "__main__":
    main()
