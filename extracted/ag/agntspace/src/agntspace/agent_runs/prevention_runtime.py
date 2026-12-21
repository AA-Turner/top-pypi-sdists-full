"""Portable prevention runner. Data from a catalog is never a command.

Use the same file inside AgntSpace or with an exported private catalog.
Requires Python 3.11+ and PyYAML. Standalone --execute also needs defusedxml.
Never mutates the working tree.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

import yaml


def digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def words(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{3,}", value.lower()))


def valid_path(path: str) -> bool:
    return bool(
        path
        and not path.startswith(("/", "-"))
        and all(p not in ("", ".", "..") for p in path.split("/"))
        and not any(c in path for c in "\x00\r\n:\\*?[]")
    )


def workflow_steps(text: str) -> dict:
    """Extract job/step identities without evaluating workflow expressions."""
    doc = yaml.load(text, Loader=yaml.BaseLoader) or {}
    steps = {}
    workflow = doc.get("name")
    for key, job in (doc.get("jobs") or {}).items():
        if not isinstance(job, dict):
            continue
        for step in job.get("steps") or []:
            if not isinstance(step, dict):
                continue
            command = (step.get("run") or step.get("uses") or "").strip()
            title = step.get("name") or ("Run " + command.split("\n")[0])
            if not title or not command:
                continue
            if (workflow, key, title) in steps:
                steps[(workflow, key, title)] = None
                continue
            steps[(workflow, key, title)] = {
                "job": job.get("name", key),
                "command": command,
                "masked": any(
                    str(s.get("continue-on-error", "")).lower() == "true"
                    or str(s.get("if", "")).replace(" ", "").lower() in {"false", "\u0024{{false}}"}
                    for s in (step, job)
                ),
                "retention": (step.get("with") or {}).get("retention-days"),
            }
    return steps


def check_step(rule: dict, steps: dict) -> str:
    """Preserve the actual lane. A renamed or rewritten check needs a new review."""
    step = steps.get((rule["workflow"], rule["job_id"], rule["label"]))
    if not step:
        return "missing workflow step"
    if step["masked"] and not rule["masked"]:
        return "workflow failure masked"
    if digest(step["command"]) != rule["command_id"]:
        return "check command changed"
    if rule.get("retention") and not step["retention"]:
        return "artifact retention removed"
    return ""


def applicable(rule: dict, paths: set[str], task: str) -> bool:
    if set(rule["scope"]) & paths:
        return True
    if not task:
        return False
    if rule["id"] in task:
        return True
    terms = words(task)
    if rule.get("class") and rule["class"].casefold() in task.casefold():
        return True
    return len(set(rule["terms"]) & terms) >= 2


def test_path(path: str) -> bool:
    return bool(
        re.search(r"(?:^|/)test_[\w.-]+\.py$|(?:^|/)[\w.-]+\.(?:test|spec)\.[cm]?[jt]sx?$", path)
    )


def disabled(text: str) -> int:
    return len(
        re.findall(
            r"(?m)^\s*(?:@(?:pytest\.mark|unittest)\.skip(?:if|If|Unless)?\b|pytest\.skip\(|(?:it|test|describe)\.(?:skip|only|todo)\b)",
            text,
        )
    )


def regression_result(case: dict, files: dict) -> tuple[str, str]:
    """Evaluate one bounded source or workflow contract. No code from the catalog is run."""
    path = case["path"]
    text = files.get(path)
    if case.get("moved_to") and isinstance(text, str) and case["import"] in text:
        path = case["moved_to"]
        text = files.get(path)
    if not isinstance(text, str) or not text.strip():
        return "review", "missing regression target: " + path
    op = case["op"]
    if op not in {"source", "ordered"}:
        try:
            doc = yaml.load(text, Loader=yaml.BaseLoader)
        except yaml.YAMLError:
            return "review", "unreadable workflow: " + path
        if not isinstance(doc, dict) or not isinstance(doc.get("jobs"), dict):
            return "review", "missing workflow jobs: " + path
    if op == "journeys":
        parsed = doc
        commands = [s.get("run", "") for j in parsed["jobs"].values() for s in j.get("steps", [])]
        for spec in case["specs"]:
            active = any(
                "playwright test" in command and spec in command.split() for command in commands
            )
            if not active and not re.search(
                r"(?m)^\s*#\s*not-in-ci:\s*" + re.escape(spec) + r"\s+\S.+", text
            ):
                return "blocked", "unaccounted journey: " + spec
        return "passed", "journeys accounted for"
    if op in {"source", "ordered"}:
        # Exact source lines or fragments, never regular expressions supplied by repositories.
        lines = [
            s.strip()
            for s in text.splitlines()
            if not s.lstrip().startswith(("//", "#", "*", "/*"))
            and not (path.lower().endswith(".sql") and s.lstrip().startswith("--"))
        ]
        code = "\n".join(lines)
        if case.get("compact"):
            code = " ".join(code.split())
        if any(s not in code for s in case.get("anchors", [])):
            return "review", "the source context changed: " + path
        if op == "source":
            bad = any(s in code for s in case.get("forbid", []))
            missing = any(s not in code for s in case.get("require", []))
            if not any(case.get(k) for k in ("forbid", "require", "alternatives")):
                raise ValueError("Empty source contract")
            if case.get("alternatives") and not any(
                all(s in code for s in group) for group in case["alternatives"]
            ):
                missing = True
            if bad or missing:
                return "blocked", "source violates the regression contract: " + path
        else:
            before, after = case["order"]
            if after not in code and not case.get("required"):
                return "review", "operation no longer found: " + path
            if after not in code or before not in code.split(after, 1)[0]:
                return "blocked", "missing prerequisite before operation: " + path
        return "passed", "source contract satisfied"
    seen = False
    substitute = False
    for job_id, job in doc["jobs"].items():
        if case.get("job") and case["job"] != job_id:
            continue
        ready = False
        for step in job.get("steps", []):
            if str(step.get("if", "")).lower().replace(" ", "") in ("false", "${{false}}"):
                continue
            run = "\n".join(
                line.split(" #", 1)[0]
                for line in step.get("run", "").splitlines()
                if not line.lstrip().startswith("#")
            )
            if op == "retention":
                if case.get("replacement") and case["replacement"] in run:
                    substitute = True
                if not step.get("uses", "").lower().startswith("actions/upload-artifact@"):
                    continue
                seen = True
                value = str((step.get("with") or {}).get("retention-days", ""))
                if not re.fullmatch(r"[1-9]\d{0,2}", value):
                    return "blocked", "missing explicit positive artifact lifetime: " + path
            elif op == "seed":
                for cmd in re.split(r"&&|;|\n", run):
                    if re.match(r"\s*npm run test(?:\s|$)", cmd):
                        seen = True
                        if not ready:
                            return "blocked", "unit tests precede seed generation: " + path
                    if cmd.strip() == case["setup"]:
                        ready = True
            elif op == "install":
                for line in re.split(r"&&|;|\n", run):
                    if line.lstrip().startswith("#"):
                        continue
                    if re.search(r"\bmkdir\s+(?:-p\s+)?(?:\./)?ui/dist\b", line):
                        ready = True
                    if re.search(
                        r"\bpip\s+install\b.*(?:\./|[\s'\u0022])server(?:[\s'\u0022\[]|$)", line
                    ):
                        seen = True
                        if not ready:
                            return "blocked", "server installed before preparing ui/dist: " + path
            elif op == "heap":
                if not any(term in run for term in case["commands"]):
                    continue
                seen = True
                options = ""
                for layer in (doc, job, step):
                    options = (layer.get("env") or {}).get("NODE_OPTIONS", options)
                if not re.search(
                    r"--max[-_]old[-_]space[-_]size(?:=|\s+)[1-9]\d*", options + " " + run
                ):
                    return "blocked", "Node heap setting absent: " + path
            else:
                raise ValueError("Unknown regression check")
    if not seen and not substitute:
        return "review", "no matching operation: " + path
    return "passed", "workflow contract satisfied"


def check_regressions(cases: list, files: dict) -> tuple[str, str]:
    if not cases:
        raise ValueError("Empty regression suite")
    outcomes = [regression_result(c, files) for c in cases]
    for status in ("blocked", "review"):
        for result in outcomes:
            if result[0] == status:
                return result
    return "passed", "regression contracts satisfied"


def evaluate(
    rule: dict, paths: set[str], task: str, tree: str, snapshot: dict, receipts: dict
) -> dict | None:
    if not applicable(rule, paths, task):
        return None
    status, reason = "review", "review the original lesson and record evidence"
    if rule["kind"] == "regression":
        status, reason = check_regressions(rule["cases"], snapshot)
    elif rule["kind"] == "workflow":
        reason = check_step(rule, snapshot.get(rule["workflow_file"], {}))
        status = (
            "review" if reason == "check command changed" else ("blocked" if reason else "passed")
        )
        for dep in rule["guards"][1:]:
            if not snapshot.get(dep):
                status, reason = "blocked", "missing check dependency: " + dep
                break
            if test_path(dep) and disabled(snapshot[dep]) > rule["disabled"][dep]:
                status, reason = "blocked", "new skip or focused test in " + dep
                break
            if dep in paths and status == "passed":
                status, reason = "review", "check dependency changed: " + dep
    elif rule["kind"] in {"test", "guard"}:
        missing = [p for p in rule["guards"] if not snapshot.get(p)]
        if missing:
            status, reason = "blocked", "missing or empty protection: " + ", ".join(missing)
        elif any(
            test_path(p) and disabled(snapshot[p]) > rule.get("disabled", {}).get(p, 0)
            for p in rule["guards"]
        ):
            status, reason = "blocked", "new skip or focused test in regression coverage"
        elif set(rule["guards"]) & paths:
            reason = "guard changed; confirm coverage was preserved"
        elif rule["kind"] == "test":
            reason = "run the referenced regression tests on this revision"
        else:
            reason = "verify the named control on this revision"
    elif rule["kind"] == "retired":
        return {"id": rule["id"], "status": "excluded", "reason": "superseded or incomplete source"}
    receipt = receipts.get(rule["id"], {})
    if (
        status == "review"
        and rule["kind"] != "regression"
        and receipt.get("tree") == tree
        and receipt.get("rule") == digest(rule)
        and receipt.get("outcome") == "passed"
        and isinstance(receipt.get("evidence"), str)
        and len(receipt["evidence"].strip()) >= 12
    ):
        status, reason = "attested", "reviewer-supplied evidence"
    return {
        "id": rule["id"],
        "status": status,
        "reason": reason,
        "title": rule["title"],
        "instruction": rule.get("reviewed_instruction")
        or rule.get("contract", rule["instruction"]),
        **({"review_evidence": rule["review_evidence"]} if rule.get("review_evidence") else {}),
        "guards": rule.get("guards", []),
        "rule": digest(rule),
        "source": rule["source"],
    }


def git(*args: str, data: bytes = b"") -> bytes:
    return subprocess.run(
        ["git", *args], input=data, capture_output=True, check=True, timeout=90
    ).stdout


def read_files(tree: str, paths: set[str]) -> dict[str, str]:
    if not re.fullmatch(r"[a-f0-9]{40,64}", tree):
        raise ValueError("Invalid tree")
    ordered = sorted(paths)
    if not all(valid_path(p) for p in ordered):
        raise ValueError("Invalid Git path")
    buf = git("cat-file", "--batch", data="".join(f"{tree}:{p}\n" for p in ordered).encode())
    pos, out = 0, {}
    for path in ordered:
        end = buf.index(b"\n", pos)
        header = buf[pos:end].split()
        pos = end + 1
        if header[-1] == b"missing":
            continue
        size = int(header[-1])
        if header[1] == b"blob":
            out[path] = buf[pos : pos + size].decode("utf-8", "replace")
        pos += size + 1
    return out


def origin() -> str:
    value = git("remote", "get-url", "origin").decode().strip()
    match = re.fullmatch(
        r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([\w.-]+/[\w.-]+?)(?:\.git)?",
        value,
        re.I,
    )
    if not match:
        raise ValueError("Expected a GitHub origin")
    return match[1].casefold()


def _junit_cases(report: Path):
    """Use the package guard or a hardened parser in the standalone export."""
    data = report.read_bytes()
    if __package__:
        from agntspace.infra.safe_xml import parse_xml_safely

        # Pytest emits UTF-8. Reject alternate encodings that obscure the DTD marker.
        if b"\x00" in data:
            raise ValueError("Invalid JUnit encoding")
        root = parse_xml_safely(data.decode("utf-8-sig"))
    else:
        try:
            from defusedxml.ElementTree import fromstring
        except ImportError as exc:
            raise ValueError("Standalone --execute requires defusedxml") from exc
        root = fromstring(data, forbid_dtd=True)
    return root.iter("testcase")


def run_pytest(paths: set[str], tree: str) -> dict[str, str]:
    """Only on explicit request in a trusted checkout. Require actual test cases per file."""
    import os
    import sys
    import tempfile

    if not paths:
        return {}
    if not all(valid_path(p) and test_path(p) and p.endswith(".py") for p in paths):
        raise ValueError("Invalid pytest selection")
    root = Path(git("rev-parse", "--show-toplevel").decode().strip())
    env = {
        k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PYTHONPATH", "PYTEST_"))
    }
    with tempfile.TemporaryDirectory(prefix="prevention-") as directory:
        dest = Path(directory) / "checkout"
        dest.mkdir()
        git("-C", str(root), "checkout-index", "--all", "--prefix=" + dest.as_posix() + "/")
        if git("write-tree").decode().strip() != tree:
            raise ValueError("The Git index changed.")
        env["PYTHONPATH"] = os.pathsep.join(str(dest / sub) for sub in ("server/src", "src"))
        report = Path(directory) / "results.xml"
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "-o",
                "junit_family=legacy",
                "--junitxml=" + str(report),
                "--",
                *sorted(paths),
            ],
            cwd=dest,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=sys.stderr,
            timeout=600,
            check=False,
        )
        if not report.is_file():
            raise ValueError("pytest produced no evidence")
        cases = _junit_cases(report)
        evidence = {}
        for case in cases:
            path = (case.get("file") or "").replace("\\", "/")
            if case.find("failure") is not None or case.find("error") is not None:
                evidence[path] = "blocked"
            elif case.find("skipped") is not None:
                if evidence.get(path) != "blocked":
                    evidence[path] = "review"
            elif not result.returncode:
                evidence.setdefault(path, "passed")
        if result.returncode and not any(evidence.get(p) == "blocked" for p in paths):
            raise ValueError("pytest could not verify the selection")
        return evidence


def assess_lessons(rules: list[dict], tracked: set[str]) -> dict[str, dict]:
    """Rebuild the lifecycle from source evidence, never from a previous retirement."""
    from collections import defaultdict

    lessons = {r["id"]: r for r in rules if r["id"].startswith("L-")}
    if len(lessons) != sum(r["id"].startswith("L-") for r in rules):
        raise ValueError("Duplicate lesson ID")
    related = defaultdict(list)
    identical = defaultdict(list)
    shared = defaultdict(int)
    for rule in rules:
        if rule["kind"] == "workflow":
            for path in rule["guards"]:
                shared[path] = max(shared[path], rule.get("peak_runs", 0))

    def rank(uid):
        rule = lessons[uid]
        return (
            rule["kind"] == "regression",
            rule.get("basis") == "annotation",
            rule["source"].get("date") or "",
            uid,
        )

    for uid, rule in lessons.items():
        repo = rule["source"]["repo"].casefold()
        cls = rule.get("class")
        if rule["kind"] == "retired":
            continue
        if cls:
            related[repo, cls].append(uid)
        # Equality is deliberately literal, including case, indentation and policy polarity.
        if (
            rule["kind"] == "review"
            and rule["instruction"].strip()
            and rule.get("basis") == "source review"
            and not rule.get("guards")
            and not rule["instruction"].startswith("Review the source and document")
        ):
            key = (repo, cls or rule["title"], tuple(sorted(rule["scope"])), rule["instruction"])
            identical[key].append(uid)
    aliases = {}
    for group in identical.values():
        canonical = max(group, key=rank)
        aliases.update({i: canonical for i in group if i != canonical})
    families = {}
    for group in related.values():
        canonical = max(group, key=rank)
        for i in group:
            families[i] = (canonical, len(group))
    result = {}
    for uid, r in lessons.items():
        family, count = families.get(uid, (aliases.get(uid, uid), 1))
        scope = set(r["scope"])
        missing = sorted(scope - tracked)
        controls = set(r.get("guards", [])) | {c["path"] for c in r.get("cases", [])}
        missing_controls = sorted(controls - tracked)
        ci = max((shared[p] for p in scope if p in tracked), default=0)
        impact = bool(
            words(r["title"] + " " + r["instruction"])
            & {
                "security",
                "privacy",
                "authentication",
                "authorization",
                "tenant",
                "consent",
                "credentials",
                "deletion",
                "secrets",
                "payments",
                "corruption",
                "irreversible",
            }
        )
        if r["kind"] == "retired":
            state, reason = "retired", "retired in the source catalog"
        elif uid in aliases:
            state, reason = "retired", "identical guidance and scope"
        elif missing_controls:
            state, reason = "investigate", "control missing, enforcement retained"
        elif r["kind"] == "regression":
            state, reason = "active", "historical regression contract"
        elif r["kind"] in {"guard", "test"}:
            state, reason = "active", "referenced control present, behavior unverified"
        elif r.get("basis") == "unresolved annotation":
            state, reason = "investigate", "unresolved guard annotation"
        elif scope and not scope.intersection(tracked):
            state, reason = "investigate", "all tracked references missing"
        elif r.get("basis") == "written policy":
            state, reason = "guidance", "written policy, no executable assertion"
        elif r.get("basis") == "explicitly unguarded":
            state, reason = "guidance", "source explicitly declares no automated control"
        elif not scope:
            state, reason = "guidance", "no resolved file trigger"
        else:
            state, reason = "review", "tracked scope without verified protection"
        result[uid] = dict(
            state=state,
            reason=reason,
            canonical=aliases.get(uid, uid),
            family=family,
            occurrences=count,
            shared_ci_peak=ci,
            impact_hint=impact,
            missing=missing,
            missing_controls=missing_controls,
            priority="archived"
            if state == "retired"
            else "high"
            if impact or ci or count > 1 or missing_controls
            else "normal",
        )
    return result


def lifecycle_index(catalog: dict, tree: str, *, verify: bool = True) -> dict:
    raw = git("ls-tree", "-r", "--name-only", "-z", tree)
    tracked = {p.decode("utf-8", "replace") for p in raw.split(b"\0") if p}
    index = assess_lessons(catalog["rules"], tracked)
    rules = [
        r
        for r in catalog["rules"]
        if r["id"] in index and r["kind"] in {"test", "guard", "regression"}
    ]
    paths = {p for r in rules for p in r.get("guards", [])}
    paths.update(
        c[k] for r in rules for c in r.get("cases", []) for k in ("path", "moved_to") if k in c
    )
    if verify and paths:
        files = {p: text.strip() for p, text in read_files(tree, paths).items()}
        for rule in rules:
            row = index[rule["id"]]
            outcome = evaluate(rule, set(), rule["id"], tree, files, {})
            row["check"] = outcome["status"]
            if outcome["status"] == "blocked" or (
                rule["kind"] == "regression" and outcome["status"] != "passed"
            ):
                row.update(state="investigate", reason=outcome["reason"], priority="high")
    return index


def relevance(catalog: dict, *, pinned: bool = False, search: str = "") -> dict:
    """Searchable inventory including retired aliases. Never executes project tests."""
    from collections import Counter

    validate_origin(catalog)
    revision = catalog["revision"] if pinned else git("write-tree").decode().strip()
    if not re.fullmatch(r"[a-f0-9]{40,64}", revision):
        raise ValueError("Expected a Git object ID")
    index = lifecycle_index(catalog, revision)
    rows = []
    for rule in catalog["rules"]:
        if rule["id"] not in index:
            continue
        row = {
            **index[rule["id"]],
            **{
                k: rule.get(k)
                for k in ("id", "title", "instruction", "class", "kind", "source", "scope", "basis")
            },
        }
        for field in ("reviewed_instruction", "review_evidence", "annotation"):
            if field in rule:
                row[field] = rule[field]
        if not search or search.casefold() in json.dumps(row, ensure_ascii=False).casefold():
            rows.append(row)
    rows.sort(
        key=lambda r: (
            {"high": 0, "normal": 1, "archived": 2}[r["priority"]],
            -r["shared_ci_peak"],
            -r["occurrences"],
            r["id"],
        )
    )
    return dict(
        repo=catalog["repo"],
        revision=revision,
        total=len(index),
        counts=dict(Counter(r["state"] for r in rows)),
        lessons=rows,
    )


def select_rules(
    rules: list[dict], index: dict, paths: set[str], task: str, audit: bool
) -> list[dict]:
    # Old task terms and exact IDs remain valid triggers after consolidation.
    selected = {
        index.get(r["id"], {}).get("canonical", r["id"])
        for r in rules
        if audit or applicable(r, paths, task)
    }
    return [r for r in rules if r["id"] in selected]


def group_guidance(findings: list[dict], index: dict) -> list[dict]:
    """Consolidate only outstanding guidance. Preserve every distinct receipt target."""
    groups = {}
    visible = []
    for finding in sorted(
        findings, key=lambda f: index.get(f["id"], {}).get("family", f["id"]) != f["id"]
    ):
        row = index.get(finding["id"])
        if row:
            finding["relevance"] = row
            if finding["status"] == "blocked":
                row.update(state="investigate", priority="high", reason=finding["reason"])
        if (
            row
            and row["state"] == "guidance"
            and finding["status"] == "review"
            and row["occurrences"] > 1
        ):
            leader = groups.setdefault(row["family"], finding)
            if leader is not finding:
                leader.setdefault("related", []).append(finding)
                continue
        visible.append(finding)
    return visible


def validate_origin(catalog: dict) -> None:
    if catalog.get("format") not in (1, 2) or catalog["checksum"] != digest(
        {k: v for k, v in catalog.items() if k != "checksum"}
    ):
        raise ValueError("Catalog changed. Regenerate and validate it before use.")
    if origin() not in {
        catalog["repo"].casefold(),
        *(a.casefold() for a in catalog.get("aliases", [])),
    }:
        raise ValueError("This catalog belongs to another repository.")


def scan(
    catalog: dict,
    *,
    task: str = "",
    receipts: dict | None = None,
    audit: bool = False,
    execute: bool = False,
) -> dict:
    validate_origin(catalog)
    tree = git("write-tree").decode().strip()
    changed = git("diff", "--cached", "--no-renames", "--name-only", "-z")
    paths = {p.decode() for p in changed.split(b"\0") if p}
    if git("write-tree").decode().strip() != tree:
        raise ValueError("The index changed during verification.")
    rules = catalog["rules"]
    index = lifecycle_index(catalog, tree, verify=False)
    applicable_rules = select_rules(rules, index, paths, task, audit)
    controls = {p for rule in applicable_rules for p in rule.get("guards", [])}
    controls.update(c["path"] for r in applicable_rules for c in r.get("cases", []))
    controls.update(
        c["moved_to"] for r in applicable_rules for c in r.get("cases", []) if c.get("moved_to")
    )
    evidence = {k: v.strip() for k, v in read_files(tree, controls).items()}
    raw = evidence.copy()
    for path in {r["workflow_file"] for r in applicable_rules if r["kind"] == "workflow"}:
        evidence[path] = workflow_steps(evidence.get(path, ""))
    findings = [
        evaluate(
            r,
            paths,
            r["id"],  # Selection already resolved old identifiers and task terms.
            tree,
            raw if r["kind"] == "regression" else evidence,
            receipts or {},
        )
        for r in applicable_rules
    ]
    if git("write-tree").decode().strip() != tree:
        raise ValueError("The index changed during verification.")
    if execute:
        selected = [
            f
            for f in findings
            if f
            and f["status"] in {"review", "attested"}
            and f["guards"]
            and all(test_path(p) and p.endswith(".py") for p in f["guards"])
        ]
        results = run_pytest({p for f in selected for p in f["guards"]}, tree)
        annotated = {r["id"] for r in applicable_rules if r.get("basis") == "annotation"}
        for f in selected:
            outcomes = {results.get(p, "review") for p in f["guards"]}
            if "blocked" in outcomes:
                f.update(status="blocked", reason="referenced pytest failed")
            elif (
                outcomes == {"passed"}
                and not paths.intersection(f["guards"])
                and f["id"] in annotated
            ):
                f.update(
                    status="passed", reason="referenced pytest cases passed on the staged tree"
                )
            elif outcomes != {"passed"}:
                f.update(status="review", reason="incomplete pytest coverage")
        if git("write-tree").decode().strip() != tree:
            raise ValueError("The index changed during verification.")
    return {
        "repo": catalog["repo"],
        "tree": tree,
        "findings": group_guidance(findings, index),
        "retired_aliases": {
            uid: row["canonical"] for uid, row in index.items() if uid != row["canonical"]
        },
        "blocked": any(f and f["status"] == "blocked" for f in findings),
        "review": any(f and f["status"] == "review" for f in findings),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--task", default="")
    parser.add_argument("--receipts", type=Path)
    parser.add_argument(
        "--execute", action="store_true", help="Run referenced pytest files in a trusted checkout."
    )
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--require-review", action="store_true")
    parser.add_argument(
        "--relevance", action="store_true", help="Report all lessons including retired copies."
    )
    parser.add_argument(
        "--pinned", action="store_true", help="Use the source revision for the relevance report."
    )
    parser.add_argument("--search", default="")
    args = parser.parse_args()
    if args.relevance:
        if args.execute or args.audit or args.require_review or args.receipts or args.task:
            parser.error("Use --relevance separately from staged enforcement.")
        print(
            json.dumps(
                relevance(
                    json.loads(args.catalog.read_text(encoding="utf-8")),
                    pinned=args.pinned,
                    search=args.search,
                ),
                indent=2,
            )
        )
        return 0
    if args.pinned or args.search:
        parser.error("--pinned and --search require --relevance")
    report = scan(
        json.loads(args.catalog.read_text(encoding="utf-8")),
        task=args.task,
        audit=args.audit,
        execute=args.execute,
        receipts=json.loads(args.receipts.read_text(encoding="utf-8")) if args.receipts else {},
    )
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 2 if report["blocked"] or (args.require_review and report["review"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
