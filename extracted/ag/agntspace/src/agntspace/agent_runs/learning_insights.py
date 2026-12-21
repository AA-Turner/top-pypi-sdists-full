"""Deterministic evidence summaries, repository suggestions and health measures."""

from __future__ import annotations

import re
from datetime import datetime
from fnmatch import fnmatchcase
from functools import cache

from agntspace.agent_runs.repeats import fold


@cache
def _stop_words() -> frozenset[str]:
    """Share one matching vocabulary between standalone prompt hooks and the server."""
    from agntspace.setup.init import _find_defaults_dir
    from agntspace.skills.loader import SkillLoader

    loader = SkillLoader(_find_defaults_dir() / "skills" / "_meta" / "lesson-loop")
    loader.load_all()
    config = loader.load_skill_config_file("lesson-loop", "matching.yaml")
    words = config.get("stop_words") if isinstance(config, dict) else None
    if not isinstance(words, list) or not all(isinstance(w, str) for w in words):
        raise ValueError("Invalid lesson-loop matching vocabulary")
    return frozenset(w.casefold() for w in words)


def tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.casefold()) if len(w) >= 3} - _stop_words()


def relevance(task: str, rule: dict) -> int:
    context = " ".join(
        str(rule.get(k) or "") for k in ("category", "class", "rule", "trigger", "title")
    )
    context += " " + str((rule.get("evidence") or {}).get("job") or "")
    return len(tokens(task) & tokens(context))


def diff_summary(data: dict) -> dict:
    # Do not keep raw patches, log bodies, or arbitrary lines of repository code.
    files = data["files"]
    return {
        "tree": ((data.get("commit") or {}).get("tree") or {}).get("sha"),
        "added": sum(f.get("additions", 0) for f in files),
        "removed": sum(f.get("deletions", 0) for f in files),
        "touched": [f["filename"] for f in files],
        "patch_terms": {
            f["filename"]: tokens(
                " ".join(
                    line[1:]
                    for line in (f.get("patch") or "")[:2000].splitlines()
                    if line.startswith(("+", "-"))
                )
            )
            for f in files[:12]
        },
    }


def diagnose(row: dict, delta: dict | None, recovery: dict | None) -> dict:
    diagnostic = row.get("error") or ""
    hypotheses = (
        (
            r"modulenotfound|cannot find module|no module named|importerror",
            "A dependency or import may be missing",
        ),
        (
            r"enoent|no such file|file not found|missing .*fixture",
            "A required file or fixture may be missing",
        ),
        (
            r"timeout|timed out|deadline exceeded",
            "A dependency or test may have exceeded its time limit",
        ),
        (
            r"expected|assertionerror|assert failed",
            "The observed behavior may differ from the test expectation",
        ),
        (
            r"permission denied|forbidden|unauthorized",
            "The job may lack access to a required resource",
        ),
        (r"enospc|no space left", "The runner may have exhausted its storage"),
        (
            r"syntaxerror|typeerror|type .*assignable",
            "A syntax or type mismatch may have reached the build",
        ),
    )
    cause = next((msg for pattern, msg in hypotheses if re.search(pattern, diagnostic, re.I)), None)
    if row.get("recovery_head") and row["recovery_head"] == row.get("head"):
        return {
            "hypothesis": "The same commit passed later. Check for intermittent behavior or environment changes.",
            "confidence": "low",
            "reasons": ["Same commit recovered"],
            "suspects": [],
        }
    delta = delta or {}
    overlap = set(delta.get("touched", [])) & set((recovery or {}).get("touched", []))
    words = tokens(diagnostic)
    linked = {
        p
        for p, terms in delta.get("patch_terms", {}).items()
        if (words & tokens(p)) or len(words & terms) >= 2
    }
    reasons = []
    if cause:
        reasons.append("Diagnostic matches a known failure pattern")
    if linked:
        reasons.append("Diagnostic terms appear in a changed path or patch")
    if overlap:
        reasons.append("Files also changed before the next passing run")
    strong = (
        cause and linked & overlap and delta.get("complete") and (recovery or {}).get("complete")
    )
    return {
        "hypothesis": cause
        or ("Inspect the overlapping changes" if overlap else "Cause unresolved"),
        "confidence": "high" if strong else "medium" if cause and (linked or overlap) else "low",
        "reasons": reasons,
        "suspects": sorted(linked & overlap)[:5] + sorted(linked ^ overlap)[:5],
        "added": delta.get("added"),
        "removed": delta.get("removed"),
    }


def active(lesson: dict) -> bool:
    return lesson["state"] not in {"retired", "reopened"}


def lifecycle(case: str, lesson: dict, lessons: dict, now: datetime, days: int) -> list[dict]:
    if not active(lesson):
        return []
    flags = []
    last = lesson.get("last_used") or lesson["approved"]
    if (now - datetime.fromisoformat(last)).days >= days:
        flags.append(
            {"kind": "Possibly obsolete", "detail": f"No relevant activity for {days} days"}
        )
    for key, other in lessons.items():
        if key == case or not active(other):
            continue
        same = lesson["trigger"] == other["trigger"]
        duplicate = (
            same
            and all(lesson.get(k) == other.get(k) for k in ("required", "profile"))
            and (lesson["rule"].casefold() == other["rule"].casefold())
        )
        mismatch = lesson["required"] != other["required"] or lesson.get("profile") != other.get(
            "profile"
        )
        polarity = r"\b(?:never|avoid|without|not|forbid|don't)\b"
        opposite = bool(re.search(polarity, lesson["rule"], re.I)) != bool(
            re.search(polarity, other["rule"], re.I)
        )
        if duplicate or (
            same
            and (mismatch or opposite)
            and (
                lesson["category"] == other["category"]
                or tokens(lesson["rule"]) & tokens(other["rule"])
            )
        ):
            flags.append(
                {
                    "kind": "Duplicate" if duplicate else "Possible conflict",
                    "detail": f"{other['category']} · {other['rule']}",
                    "case": key,
                    "version": other["version"],
                }
            )
    return flags


def suggestions(row: dict, sources: dict[str, dict]) -> list[dict]:
    if not row.get("error") and not row.get("step"):
        return []
    from agntspace.agent_runs.continuous import identity

    found = []
    for repo, lessons in sources.items():
        for lesson in lessons.values():
            if lesson["state"] not in {"verified", "effective"}:
                continue
            evidence = lesson["evidence"]
            exact = row.get("error") and evidence.get("error_id") == identity(fold(row["error"]))
            related = (
                row.get("step")
                and row["step"] == evidence.get("step")
                and row.get("job") == evidence.get("job")
                and any(fnmatchcase(p, lesson["trigger"]) for p in row.get("files", []))
            )
            if exact or related:
                found.append(
                    {
                        "source": repo,
                        "basis": "Same diagnostic" if exact else "Same job, step and paths",
                        **{
                            k: lesson[k]
                            for k in ("category", "rule", "trigger", "required", "profile")
                        },
                    }
                )
    return found[:3]


def health(rows: list[dict]) -> dict:
    versions = [r["lesson"] for r in rows if r["lesson"] and r["lesson"]["state"] != "retired"]
    live = [v for v in versions if active(v)]
    return {
        "reviewed": len(versions),
        "findings": sum(not r["lesson"] or r["lesson"]["state"] != "retired" for r in rows),
        "covered": len(live),
        "delivered": sum(v["delivered"] > 0 for v in versions),
        "adopted": sum(v["passed"] > 0 for v in versions),
        "offers": sum(sum(v.get("agent_offers", {}).values()) for v in versions),
        "linked": sum(v["agent_applied"] for v in versions),
        "verified_agents": {agent: sum(v.get("agent_verified", {}).get(agent, 0) for v in versions)
                            for agent in ("codex", "claude")},
        "effective": sum(v["state"] == "effective" for v in versions),
        "reopened": len(versions) - len(live),
        **{
            k: sum(v.get(k, 0) for v in versions)
            for k in (
                "blocked",
                "clean",
                "recurrences",
                "misses",
                "observed",
                "unlinked",
                "before",
                "before_failed",
                "after",
            )
        },
    }
