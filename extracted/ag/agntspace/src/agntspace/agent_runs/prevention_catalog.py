"""Build repository-scoped prevention controls from parsed lessons and CI history."""

from __future__ import annotations

import re
from collections import Counter, defaultdict

from .prevention_runtime import digest, disabled, test_path, valid_path, words, workflow_steps
from .repeats import job_base

REFERENCE = re.compile(
    r"(?<![\w./-])[\w.@-]+(?:/[\w.@-]+)*\.(?:[cm]?[jt]sx?|py|sql|sh|cs|go|rs|yml|yaml|toml|json|css|html|vue)\b",
    re.I,
)


def resolve_annotation(annotation: str, tracked: set[str]) -> tuple[str, list[str]]:
    """Recognize a leading exact tracked path even for hooks without a suffix."""
    text = annotation.strip()
    if re.match(r"^\(?none(?: yet)?(?:\s*[-—–)]|$)", text, re.I):
        return "explicitly unguarded", []
    match = re.match(r"^['\x60]?([\w./-]+)['\x60]?(?:\s|$)", text)
    if not match:
        return "unresolved annotation", []
    path = match[1]
    if path not in tracked or not valid_path(path):
        return "unresolved annotation", []
    if path.lower().endswith((".md", ".rst", ".txt")):
        return "written policy", [path]
    if "/" in path and (
        not path.rsplit("/", 1)[1].count(".") or path.lower().endswith((".ps1", ".bash", ".zsh"))
    ):
        return "annotation", [path]
    return "unresolved annotation", []


def resolve_flags(catalog: dict, annotations: dict[str, str], files: dict[str, str]) -> dict:
    """Refresh only unresolved annotations using source text and tracked contents."""
    import json

    if catalog["checksum"] != digest({k: v for k, v in catalog.items() if k != "checksum"}):
        raise ValueError("Invalid input catalog")
    body = json.loads(json.dumps(catalog))
    available = {p for p, t in files.items() if t.strip()}
    for rule in body["rules"]:
        if rule.get("basis") != "unresolved annotation" or rule["kind"] != "review":
            continue
        annotation = annotations.get(rule["id"], "")
        basis, paths = resolve_annotation(annotation, available)
        if basis == "unresolved annotation":
            continue
        rule.update(basis=basis, annotation=annotation, scope=sorted(set(rule["scope"] + paths)))
        if basis == "annotation":
            rule.update(guards=paths, kind="guard", disabled={})
    body.pop("checksum")
    return {**body, "checksum": digest(body)}


def compile_catalog(
    repo: str,
    revision: str,
    entries: list,
    files: list,
    workflows: dict,
    incidents: list,
    aliases: tuple = (),
    *,
    read_controls,
) -> dict:
    tracked = set(files)
    suffixes = defaultdict(list)
    for path in files:
        if valid_path(path):
            parts = path.split("/")
            for n in range(len(parts)):
                suffixes["/".join(parts[n:]).casefold()].append(path)

    def refs(text):
        return sorted(
            {
                paths[0]
                for ref in REFERENCE.findall(text or "")
                if len(paths := suffixes[ref.casefold()]) == 1
            }
        )

    source = {"repo": repo, "revision": revision}
    steps = [
        (path, key, spec)
        for path, data in workflows.items()
        for key, spec in workflow_steps(data).items()
    ]
    rules = []
    priorities = []
    mapped = {}
    for incident in sorted(incidents, key=lambda x: -x["runs"]):
        workflow, label, job = (incident[k] or "" for k in ("workflow", "step", "job"))
        ranking = dict(
            workflow=workflow,
            step=label,
            job=job,
            runs=incident["runs"],
            id=None,
            signature=digest(incident["key"]),
        )
        priorities.append(ranking)
        matches = [
            (p, k, s)
            for p, k, s in steps
            if s
            and k[0] == workflow
            and k[2] == label
            and (not job or job in (k[1], job_base(s["job"])))
        ]
        if len(matches) != 1:
            continue
        path, key, spec = matches[0]
        uid = "CI-" + digest([repo, path, key])[:20]
        ranking["id"] = uid
        if uid not in mapped:
            dependencies = sorted(
                {
                    ref.removeprefix("./")
                    for ref in spec["command"].split()
                    if ref.removeprefix("./") in tracked
                    and valid_path(ref.removeprefix("./"))
                    and REFERENCE.fullmatch(ref.removeprefix("./"))
                    and not ref.endswith((".yaml", ".yml"))
                }
            )
            mapped[uid] = dict(
                id=uid,
                kind="workflow",
                source={**source, "path": path},
                scope=[path, *dependencies],
                guards=[path, *dependencies],
                terms=[],
                workflow_file=path,
                workflow=workflow,
                job_id=key[1],
                label=label,
                command_id=digest(spec["command"]),
                masked=spec["masked"],
                retention=bool(spec["retention"]),
                title=f"{workflow} / {key[1]} / {label}",
                instruction="Keep the check enabled and review changes to its command.",
                peak_runs=incident["runs"],
            )
    rules.extend(mapped.values())
    annotations = {}
    counts = Counter()
    for entry in entries:
        title = entry["title"]
        identity = (repo, entry["path"], entry["date"], title)
        counts[identity] += 1
        uid = "L-" + digest([identity, counts[identity]])[:20]
        if entry.get("guard"):
            annotations[uid] = entry["guard"]
        scope = refs(entry["text"])
        explicit = refs(entry.get("guard"))
        named_tests = [p for p in scope if test_path(p)]
        guards = explicit or ([] if entry.get("guard") else named_tests)
        kind = "review"
        if guards:
            kind = "test" if all(test_path(p) for p in guards) else "guard"
        if re.search(r"^\W*(?:superseded|retracted|obsolete)\b", title, re.I):
            kind = "retired"
            guards = []
        text = entry["text"].split("\n", 1)[-1].strip()
        instruction = (
            entry.get("rule")
            or "Review the source and document the preventive action. " + text[:650]
        )
        rules.append(
            dict(
                id=uid,
                source={
                    **source,
                    "path": entry["path"],
                    "date": entry["date"],
                    "occurrence": counts[identity],
                },
                title=title,
                instruction=instruction,
                scope=sorted(set(scope + guards)),
                guards=guards,
                kind=kind,
                basis="annotation"
                if explicit
                else (
                    "unresolved annotation"
                    if entry.get("guard")
                    else "test mention"
                    if guards
                    else "source review"
                ),
                terms=sorted(w for w in words(title) if len(w) >= 5),
                **{"class": entry.get("cls")},
            )
        )
    if len({r["id"] for r in rules}) != len(rules):
        raise ValueError("Duplicate rule identity")
    controls = {
        **workflows,
        **read_controls({p for r in rules for p in r["guards"] if p not in workflows}),
    }
    for rule in rules:
        if rule["kind"] == "workflow":
            rule["disabled"] = {p: disabled(controls[p]) for p in rule["guards"] if test_path(p)}
        if rule["kind"] in {"guard", "test"}:
            if not all(controls.get(p, "").strip() for p in rule["guards"]):
                rule.update(kind="review", basis="empty or missing control", guards=[])
            else:
                rule["disabled"] = {
                    p: disabled(controls[p]) for p in rule["guards"] if test_path(p)
                }
    catalog = dict(
        format=1,
        repo=repo,
        revision=revision,
        aliases=list(aliases),
        rules=rules,
        priorities=priorities,
    )
    catalog = {**catalog, "checksum": digest(catalog)}
    extra = {path for a in annotations.values() for path in resolve_annotation(a, tracked)[1]}
    return resolve_flags(catalog, annotations, read_controls(extra)) if extra else catalog


def validate_catalog(catalog: dict, snapshot: dict) -> dict:
    """Exercise each rule at its pinned revision and challenge the result with negative controls."""
    from .prevention_runtime import evaluate

    tree = catalog["revision"]
    totals = Counter()
    for rule in catalog["rules"]:
        uid = rule["id"]
        proof = {
            uid: dict(outcome="passed", tree=tree, rule=digest(rule), evidence="validation fixture")
        }

        def expect(status, files, receipts=None, rev=tree, rule=rule, uid=uid):
            result = evaluate(rule, set(), uid, rev, files, receipts or {})
            if not result or result["status"] != status:
                raise ValueError(f"{uid} failed validation for {status}")

        if rule["kind"] == "retired":
            expect("excluded", snapshot)
            totals["excluded"] += 1
            continue
        if rule["kind"] == "workflow":
            expect("passed", snapshot)
        else:
            expect("review", snapshot)
            expect("attested", snapshot, proof)
            expect("review", snapshot, proof, "other")
            totals["evidence_checks"] += 1
        for path in rule["guards"]:
            expect("blocked", {**snapshot, path: None if rule["kind"] != "workflow" else {}}, proof)
            totals["removal_checks"] += 1
            if test_path(path):
                expect(
                    "blocked",
                    {
                        **snapshot,
                        path: snapshot[path]
                        + "\n"
                        + ("@pytest.mark.skip" if path.endswith(".py") else "test.only('x')"),
                    },
                    proof,
                )
                totals["test_checks"] += 1
            if rule["kind"] == "workflow" and path == rule["workflow_file"] and not rule["masked"]:
                key = rule["workflow"], rule["job_id"], rule["label"]
                expect("blocked", {path: {key: {**snapshot[path][key], "masked": True}}}, proof)
                totals["mask_checks"] += 1
    return dict(totals)
