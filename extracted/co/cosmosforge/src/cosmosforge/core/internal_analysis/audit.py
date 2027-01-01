"""Standalone TraceLab-compatible contract used by the Harbor verifier and host."""

from collections import Counter


LABELS = {f"{letter}{i}" for letter, count in zip("ABCDEFG", (7, 3, 5, 6, 2, 3, 1))
          for i in range(1, count + 1)}


def validate(data, manifest):
    trials = manifest["trials"]
    failed = {t["index"]: t for t in trials if t["reward"] != 1}
    if not isinstance(data, dict) or set(data) - {"verdict", "defect", "findings"}:
        raise ValueError("Invalid audit response")
    verdict = data.get("verdict")
    defect = data.get("defect", "")
    if not isinstance(defect, str) or bool(defect.strip()) != (verdict == "defect"):
        raise ValueError("Only a defect verdict requires a defect explanation")
    findings = data.get("findings")
    if not isinstance(findings, list):
        raise ValueError("Expected findings array")
    primary = {}
    for row in findings:
        if not isinstance(row, dict) or set(row) - {"trial", "primary", "label", "gate", "evidence", "step"}:
            raise ValueError("Invalid finding")
        i = row.get("trial")
        if type(i) is not int or i not in failed or type(row.get("primary")) is not bool:
            raise ValueError("Findings must reference failed trials and have boolean primary flags")
        if (not isinstance(row.get("label"), str) or row["label"] not in LABELS
                or not isinstance(row.get("evidence"), str) or not row["evidence"].strip()
                or not isinstance(row.get("gate", ""), str)):
            raise ValueError(f"Invalid label, gate or evidence for trial {i}")
        step = row.get("step")
        if step is not None and (type(step) is not int or step not in failed[i].get("step_ids", [])):
            raise ValueError(f"Unknown step for trial {i}")
        if row["primary"]:
            if i in primary:
                raise ValueError(f"Multiple primary causes for trial {i}")
            primary[i] = row["label"]
    if primary.keys() != failed.keys():
        raise ValueError("Each failed trial needs a primary cause")
    excluded = {i: label for i, label in primary.items() if label.startswith(("F", "G"))}
    expected = "insufficient_evidence" if len(excluded) == len(failed) else "valid"
    if (failed and verdict not in (expected, "defect")) or (not failed and verdict != "skipped"):
        raise ValueError("Verdict inconsistent with primary causes")
    n = len(trials) - len(excluded)
    successes = len(trials) - len(failed)
    effective = {"n": n, "successes": successes, "success_rate": successes / n if n else None,
                 "outcome": "insufficient" if n < 3 else "all" if successes == n else "zero" if not successes else "band",
                 "excluded": [{"trial": i, "label": excluded[i]} for i in sorted(excluded)]}
    return {**data, "schema_version": 1, "rollout_run_id": manifest["rollout_run_id"],
            "summary": f"{len(failed)} failed, {len(excluded)} excluded, {successes}/{n} effective successes",
            "trials": [{k: t[k] for k in ("index", "reward", "state", "model", "harness") if k in t}
                       for t in trials], "effective": effective}


def summarize(reports):
    verdicts, causes = Counter(), Counter()
    successes = n = total = 0
    for report in reports:
        total += 1
        for check in (report or {}).get("checks", []):
            data = (check.get("harbor_report") or {}).get("trace_audit")
            if data:
                verdicts[data["verdict"]] += 1
                causes.update(f["label"] for f in data["findings"] if f["primary"])
                successes += data["effective"]["successes"]
                n += data["effective"]["n"]
    audited = sum(verdicts.values()) - verdicts["skipped"]
    failures = sum(causes.values())
    return {"total": total, "audited": audited, "verdicts": dict(verdicts), "primary": dict(causes),
            "defect_rate": verdicts["defect"] / audited if audited else None,
            "environment_rate": sum(causes[k] for k in ("F1", "F2", "F3")) / failures if failures else None,
            "effective": {"successes": successes, "n": n, "success_rate": successes / n if n else None}}
