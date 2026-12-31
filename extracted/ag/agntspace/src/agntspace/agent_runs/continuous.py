"""Reviewed, repository-local CI lessons. One writer in the web process.

Failure text and filenames are evidence, never executable instructions. Only a
reviewed rule can become a check. No repository write permission is needed.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
import secrets
import time
from datetime import UTC, datetime
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

from agntspace.agent_runs import checkout_learning as checkout
from agntspace.agent_runs import learning_insights as insights
from agntspace.agent_runs import learning_replay as replay
from agntspace.agent_runs.learning_agents import fingerprint
from agntspace.agent_runs.learning_checks import PROFILES
from agntspace.agent_runs.repeats import fold, job_base, parse_lessons, signature
from agntspace.automation.lesson_loop_proposer import EXPECTED, KIND_GAP, load_decisions
from agntspace.infra.atomic_file import read_text_retrying, write_text_atomic

log = logging.getLogger(__name__)


def identity(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()[:32]


def clean(value: str, label: str, minimum: int, maximum: int) -> str:
    text = " ".join(value.split())
    if not minimum <= len(text) <= maximum or not text.isprintable():
        raise ValueError(f"{label} needs {minimum}–{maximum} printable characters.")
    if re.search(r"<[^>]*>|\{\{|\b(?:todo|tbd|unknown|placeholder|fixme)\b", text, re.I):
        raise ValueError(f"Finish the {label.lower()} before approving.")
    return text


def validate(fields: dict, day: str) -> dict:
    slug = fields.get("category", "").strip()
    if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", slug) or not 2 <= len(slug) <= 80:
        raise ValueError("Use a lowercase class like missing-schema-test.")
    cause = clean(fields.get("cause", ""), "Cause", 12, 600)
    rule = clean(fields.get("rule", ""), "Prevention rule", 12, 300)
    if cause.casefold() == rule.casefold():
        raise ValueError("Explain how to prevent the cause separately.")
    profile = fields.get("profile", "paths")
    if profile not in PROFILES:
        raise ValueError("Select a supported local check.")
    ci_job = fields.get("ci_job", "").strip()
    ci_step = fields.get("ci_step", "").strip()
    if profile != "paths":
        ci_job = clean(ci_job, "GitHub job", 1, 180)
        ci_step = clean(ci_step, "GitHub step", 1, 180)
    else:
        ci_job = ci_step = ""
    avoid = fields.get("avoid", "").strip()
    if avoid:
        avoid = clean(avoid, "Unsuccessful approach", 8, 300)
    patterns = []
    for field in ("trigger", "required"):
        glob = clean(fields.get(field, ""), "Path pattern", 1, 200)
        if (glob.startswith("/") or any(part in {"", "..", "."} for part in glob.split("/"))
                or any(c in glob for c in "\\:[]") or not any(c.isalnum() for c in glob)):
            raise ValueError("Use a repository-relative path or glob, for example src/*.py.")
        patterns.append(glob)
    trigger, required = patterns
    if trigger == required:
        raise ValueError("Choose a distinct companion file or test.")
    suffix = "" if profile == "paths" else f" + {profile}"
    text = (f"## {day} — {slug}\n**Class:** {slug}\n**Guard:** {trigger} requires {required}{suffix}\n\n"
            f"**Pattern.** {cause}\n\n**Prevention.** {rule}\n")
    if avoid:
        text += f"\n**Did not work.** {avoid}\n"
    entry = parse_lessons([("tasks/lessons.md", text, True)])
    if len(entry) != 1 or entry[0]["cls"] != slug or not entry[0]["rule"] or not entry[0]["guard"]:
        raise ValueError("The lesson cannot be read back. Check its class, rule and guard.")
    return dict(category=slug, cause=cause, rule=rule, trigger=trigger, required=required, profile=profile, markdown=text, ci_job=ci_job, ci_step=ci_step, avoid=avoid, maintenance=fields.get("maintenance", 0))


def guard(lesson: dict, files: list[str]) -> str:
    """A distinct companion must be added or modified. Paths never become shell input."""
    triggers = {p for p in files if fnmatchcase(p, lesson["trigger"])}
    if not triggers:
        return "outside"
    companions = {p for p in files if fnmatchcase(p, lesson["required"])}
    return "passed" if companions and len(triggers | companions) >= 2 else "blocked"


def _moment(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


def _paths(data: dict) -> tuple[list[str], bool]:
    files = data.get("files") or []
    return [f["filename"] for f in files if f.get("status") != "removed"], len(files) < 300


def _same_job(run: dict, item: dict) -> list[dict]:
    return [j for j in run.get("jobs") or [] if job_base(j.get("name")) in item["job_names"]]


def candidates(repo: str, full: dict, history: list[dict], decisions: dict) -> dict:
    """Locate the failing commit and the last passing job on that same branch."""
    out = {}
    runs = sorted(history, key=lambda r: r.get("updated") or "", reverse=True)
    by_key: dict[str, dict] = {}
    for run in runs:
        for j in run.get("jobs") or []:
            if j.get("conclusion") == "failure":
                by_key.setdefault(signature(run.get("name") or "", j), run)
    for it in full["items"]:
        key = it["key"]
        if it.get("unread") or (decisions.get(f"{KIND_GAP}:{repo}:{key}") or {}).get("decision") == EXPECTED:
            continue
        bad = by_key.get(key, {})
        branch = bad.get("branch")
        previous = next((r for r in runs if branch and r.get("branch") == branch
                         and r.get("name") == it["workflow"] and r.get("updated", "") < bad.get("updated", "")
                         and r.get("conclusion") == "success" and r.get("workflow_id") == bad.get("workflow_id")
                         and any(j.get("conclusion") == "success" for j in _same_job(r, it))), {})
        row = {k: it.get(k) for k in ("workflow", "job", "job_names", "step", "error", "runs", "first",
                                      "last", "url", "recorded", "local")}
        row.update(id=identity(key), head=bad.get("head_sha"), base=previous.get("head_sha"),
                   branch=branch, workflow_id=bad.get("workflow_id"), previous=previous.get("url"))
        later = next((r for r in reversed(runs) if branch and r.get("branch") == branch
                      and r.get("name") == it["workflow"] and r.get("workflow_id") == bad.get("workflow_id")
                      and (r.get("updated") or "") > (bad.get("updated") or "")
                      and r.get("conclusion") == "success"
                      and any(j.get("conclusion") == "success" for j in _same_job(r, it))), {})
        row.update(recovery_head=later.get("head_sha"), recovery=later.get("url"))
        # Use the same job population before and after approval, including unrelated changes.
        eligible = [r for r in runs if r.get("name") == it["workflow"]
                    and r.get("workflow_id") == bad.get("workflow_id") and _same_job(r, it)
                    and any(j.get("conclusion") in ("success", "failure") for j in _same_job(r, it))]
        row["baseline_total"] = len(eligible)
        row["baseline_failed"] = sum(any(j.get("conclusion") == "failure"
                                        and signature(it["workflow"], j) == key for j in _same_job(r, it))
                                     for r in eligible)
        out[row["id"]] = row
    return out


class ContinuousLearning:
    def __init__(self, vault: Path, config: dict, now: Any = None) -> None:
        from .lesson_registry import LessonRegistry

        self.registry = LessonRegistry(vault)
        self.vault = vault
        self.config = config
        self.now = now or (lambda: datetime.now(UTC))
        self.lock = asyncio.Lock()
        self.pending: dict[str, dict] = {}
        self.changes: dict[tuple, dict] = {}
        self.health: dict[str, str] = {}
        self.plans: dict[str, tuple] = {}
        self.tickets: dict[str, tuple] = {}
        self.samples: dict[str, list] = {}
        self.stats: dict[str, dict] = {}

    def path(self, repo: str) -> Path:
        return self.vault / "agntspace" / "system" / "lesson-loop" / "reviewed" / (identity(repo.lower()) + ".json")

    def read(self, repo: str) -> dict:
        # `dashboard()` and `observe()` read outside the lock, so on Windows a
        # read can meet a save renaming over the file; retried, not raised.
        try:
            data = json.loads(read_text_retrying(self.path(repo)))
        except FileNotFoundError:
            return {}
        if data["repo"] != repo.lower():
            raise ValueError("The lesson store belongs to another repository.")
        for entry in data["lessons"].values():
            entry.setdefault("profile", "paths")
            entry.setdefault("runs_seen", [])
            entry.setdefault("agent_links", {})
            entry.setdefault("agent_offers", {})
            entry.setdefault("agent_verified", {})
            entry.setdefault("avoid", "")
            if entry["profile"] != "paths" and not entry.get("ci_step") and insights.active(entry):
                entry.update(state="reopened", reason="Configure independent CI verification")
                entry["outcomes"] = {k: "unlinked" if v == "clean" else v for k, v in entry["outcomes"].items()}
            if "applications" not in entry:
                # Earlier versions did not bind passes to trees. Keep their history as observations only.
                entry.update(applications={}, passed=0)
                entry["outcomes"] = {k: "unlinked" if v == "clean" else v for k, v in entry["outcomes"].items()}
                if insights.active(entry):
                    entry["state"] = "validated"
        return data["lessons"]

    def save(self, repo: str, lessons: dict) -> None:
        # A writer-unique temporary file and a bounded retry of the rename:
        # on Windows a reader holding the file open (`dashboard()` and
        # `observe()` read outside the lock) or a scanner refuses the rename
        # for milliseconds (WinError 5 / 32). Once failed a pre-push on
        # 2026-12-27; see tests/unit/agent_runs/test_continuous_save_retry.py.
        write_text_atomic(
            self.path(repo),
            json.dumps({"repo": repo.lower(), "lessons": lessons}, ensure_ascii=False),
        )

    async def review(self, repo: str, case: str, revision: str, version: int, fields: dict, retire: bool = False) -> dict:
        async with self.lock:
            lessons = await asyncio.to_thread(self.read, repo)
            old = lessons.get(case, {})
            evidence = self.pending.get(repo, {}).get(case) or old.get("evidence")
            if not evidence or revision != evidence["revision"] or version != old.get("version", 0):
                raise ValueError("Evidence or review changed. Reload before saving.")
            now = self.now().astimezone(UTC)
            if retire:
                if not old:
                    raise ValueError("Only a reviewed lesson can be retired.")
                target = fields.get("merge_into")
                if target:
                    other = lessons.get(target)
                    flags = insights.lifecycle(case, old, lessons, now, self.config.get("stale_days", 90))
                    if (not other or other["version"] != fields.get("merge_version")
                            or not any(f.get("case") == target and f["kind"] == "Duplicate" for f in flags)):
                        raise ValueError("The duplicate changed. Refresh and review both versions.")
                    other["aliases"] = sorted(set(other.get("aliases", [])) | {case} | set(old.get("aliases", [])))
                    other["version"] += 1
                    old["merged_into"] = target
                old.update(state="retired", version=version + 1, retired=now.isoformat())
            else:
                if old.get("merged_into"):
                    raise ValueError("This finding was consolidated. Revise the surviving lesson.")
                approved = validate(fields, now.date().isoformat())
                prior = list(old.get("prior", []))
                if old:
                    prior.append({k: v for k, v in old.items() if k != "prior"})
                # Keep the source link and identity. Diagnostics and repository excerpts stay in the CI cache.
                durable = {k: v for k, v in evidence.items() if k not in {"error", "recorded", "analysis"}}
                if evidence.get("error"):
                    durable["error_id"] = identity(fold(evidence["error"]))
                negatives = list(old.get("negatives", []))
                if old.get("state") == "reopened" or (old.get("state") == "retired" and old.get("reason")):
                    negatives.append({"rule": old["rule"], "reason": old.get("reason"), "run": old.get("last_run")})
                    if not approved["avoid"]:
                        approved["avoid"] = "Previous rule failed: " + old["rule"][:270]
                lessons[case] = dict(**approved, evidence=durable, negatives=negatives[-10:],
                                     agent_links={}, agent_offers={}, agent_verified={}, version=version + 1, prior=prior,
                                     state="validated", approved=now.isoformat(), delivered=0,
                                     checks=0, blocked=0, passed=0, outcomes={}, applications={},
                                     aliases=old.get("aliases", []), runs_seen=[])
            await asyncio.to_thread(self.save, repo, lessons)
            return self.public(lessons[case])

    def public(self, lesson: dict) -> dict:
        out = {k: v for k, v in lesson.items() if k not in ("prior", "outcomes", "evidence", "applications", "aliases", "verified_trees", "runs_seen", "agent_links", "blocked_trees")}
        outcomes = [v for v in lesson["outcomes"].values() if v != "outside"]
        return {**out, "agent_applied": len(lesson.get("agent_links", {})),
                "lifetime_repeats": sum(list(v.get("outcomes", {}).values()).count("repeat")
                                        for v in [*lesson.get("prior", []), lesson]),
                "before": lesson["evidence"].get("baseline_total", 0),
                "before_failed": lesson["evidence"].get("baseline_failed", 0),
                "after": len(lesson.get("runs_seen", [])), "unlinked": outcomes.count("unlinked"), "observed": len(outcomes), "clean": outcomes.count("clean"),
                "recurrences": outcomes.count("repeat"), "misses": outcomes.count("miss"),
                "target": self.config.get("clean_runs", 5)}

    async def dashboard(self, repo: str, compare: tuple[str, ...] = ()) -> dict:
        lessons = await asyncio.to_thread(self.read, repo)
        current = self.pending.get(repo, {})
        sources = {}
        for source in compare:
            if source.lower() != repo.lower():
                sources[source] = await asyncio.to_thread(self.read, source)
        peers = {r: self.pending.get(r, {}) for r in (repo, *compare)}
        rows = []
        for key in dict.fromkeys([*current, *lessons]):
            saved = lessons.get(key)
            evidence = current.get(key) or saved["evidence"]
            flags = insights.lifecycle(key, saved, lessons, self.now(), self.config.get("stale_days", 90)) if saved else []
            rows.append({"evidence": evidence,
                         "related": replay.correlations(repo, evidence, peers),
                         "backtest": replay.backtest(self.samples.get(repo, []), key, evidence, saved) if saved else None, "lesson": self.public(saved) if saved else None,
                         "flags": flags, "suggestions": insights.suggestions(evidence, sources) if not saved else []})
        rows.sort(key=lambda row: (row["lesson"] or {}).get("state") != "reopened")
        stats = self.stats.get(repo, {})
        health = insights.health(rows)
        folder = checkout.directory(self.vault, repo)
        if (folder / "approved.json").is_file():
            try:
                catalog = await asyncio.to_thread(checkout.catalog_at, folder, repo)
                health["checkout"] = await asyncio.to_thread(checkout.status, folder, catalog)
            except Exception:
                log.warning("Cannot read checkout receipts for %s", repo)
                health["checkout"] = None
        return {"repo": repo, "replay": stats, "economics": replay.economics(lessons, stats, self.config), "ready": repo in self.pending, "warning": self.health.get(repo), "items": rows, "health": health}

    async def for_failure(self, repo: str, error: str) -> dict | None:
        """A failure lookup lacks workflow and job. Only serve a unique diagnostic match."""
        if not error.strip():
            return None
        fingerprint = identity(fold(error))
        async with self.lock:
            lessons = await asyncio.to_thread(self.read, repo)
            hits = [entry for entry in lessons.values()
                    if insights.active(entry) and any(e["evidence"].get("error_id") == fingerprint
                        for e in [entry, *(lessons[k] for k in entry.get("aliases", []) if k in lessons)])]
            if len(hits) != 1:
                return None
            lesson = hits[0]
            lesson["delivered"] += 1
            lesson["last_used"] = self.now().isoformat()
            await asyncio.to_thread(self.save, repo, lessons)
            return {"path": "Continuous Learning", "title": lesson["category"], "date": lesson["approved"][:10],
                    "cls": lesson["category"], "rule": lesson["rule"], "match": "Reviewed diagnostic",
                    "before_first": False}

    async def guidance(self, repo: str, task: str, paths: list[str] | None = None, *, preview: bool = False) -> list[dict]:
        """Only reviewed guidance crosses the agent boundary. No raw CI text or patches."""
        async with self.lock:
            lessons = await asyncio.to_thread(self.read, repo)
            ranked = []
            for key, lesson in lessons.items():
                if lesson["state"] in {"retired", "reopened"}:
                    continue
                score = insights.relevance(task, lesson)
                if paths is None and not score:
                    continue
                result = guard(lesson, paths) if paths is not None else "advice"
                if result != "outside":
                    ranked.append((score, key, result))
            ranked.sort(reverse=True)
            if paths is None:
                ranked = ranked[:self.config.get("brief_limit", 4)]
            items = []
            for _, key, result in ranked:
                lesson = lessons[key]
                if not preview and paths is None:
                    lesson["delivered"] += 1
                    lesson["last_used"] = self.now().isoformat()
                if result == "passed" and lesson["profile"] != "paths":
                    result = "pending"
                items.append({**{k: lesson[k] for k in ("category", "rule", "trigger", "required", "profile", "version", "avoid")},
                              "case": key, "result": result})
            if items and not preview and paths is None:
                await asyncio.to_thread(self.save, repo, lessons)
            return items

    async def offer(self, repo: str, agent: str, session: str, terms: list[str]) -> dict:
        """A returned one-use ticket links an agent brief to a later checked tree."""
        if agent not in {"claude", "codex"} or not re.fullmatch("[0-9a-f]{32}", session):
            raise ValueError("Invalid agent or session")
        async with self.lock:
            lessons = await asyncio.to_thread(self.read, repo)
            ranked = []
            for key, entry in lessons.items():
                if not insights.active(entry):
                    continue
                context = " ".join((entry["category"], entry["rule"], entry["trigger"], entry["evidence"]["job"]))
                score = len(set(terms).intersection(fingerprint(t) for t in insights.tokens(context)))
                if score:
                    ranked.append((score, key))
            items, versions = [], {}
            for _, key in sorted(ranked, reverse=True)[:3]:
                entry = lessons[key]
                item = {k: entry[k] for k in ("category", "rule", "trigger", "required", "avoid", "profile")}
                if not item["avoid"] and entry.get("negatives"):
                    item["avoid"] = "Earlier unsuccessful rule: " + entry["negatives"][-1]["rule"]
                if len(json.dumps([*items, item]).encode()) > 1350:
                    break
                items.append(item)
                versions[key] = entry["version"]
                offers = entry["agent_offers"]
                offers[agent] = offers.get(agent, 0) + 1
                entry["delivered"] += 1
                entry["last_used"] = self.now().isoformat()
            if not items:
                return {"items": []}
            await asyncio.to_thread(self.save, repo, lessons)
            ticket = secrets.token_urlsafe(18)
            if len(self.tickets) >= 1024:
                self.tickets.pop(next(iter(self.tickets)))
            self.tickets[ticket] = (time.monotonic(), repo, agent, session, versions)
            return {"repo": repo, "items": items, "adoption": ticket}

    async def preflight(self, repo: str, paths: list[str], tree: str, receipt: str, results: dict,
                        adoption: str = "", seconds: float = 0) -> dict:
        """A one-use plan binds delivery, version, paths and staged tree before execution."""
        if not re.fullmatch("[0-9a-f]{40}", tree):
            raise ValueError("A staged Git tree is required.")
        now = time.monotonic()
        self.plans = {k: v for k, v in self.plans.items() if now - v[0] < 1200}
        if not receipt:
            items = await self.guidance(repo, "", paths, preview=True)
            token = secrets.token_urlsafe(24)
            if len(self.plans) >= 512:
                self.plans.pop(next(iter(self.plans)))
            self.plans[token] = (now, repo, tree, identity(json.dumps(paths)), items, adoption)
            return {"repo": repo, "receipt": token, "items": items,
                    "blocked": any(i["result"] == "blocked" for i in items)}
        async with self.lock:
            plan = self.plans.pop(receipt, None)
            if not plan or plan[1:4] != (repo, tree, identity(json.dumps(paths))):
                raise ValueError("Check expired or index changed. Run again.")
            lessons = await asyncio.to_thread(self.read, repo)
            if adoption != plan[5]:
                raise ValueError("The agent brief changed.")
            ticket = self.tickets.get(adoption)
            if adoption and (not ticket or ticket[1] != repo or now - ticket[0] > 86400):
                raise ValueError("The agent reference is invalid or expired.")
            items = plan[4]
            actual = {k: v["version"] for k, v in lessons.items() if insights.active(v) and guard(v, paths) != "outside"}
            if actual != {i["case"]: i["version"] for i in items}:
                raise ValueError("Rules changed. Run the check again.")
            if ticket and any(lessons.get(k, {}).get("version") != v or not insights.active(lessons[k])
                              for k, v in ticket[4].items()):
                raise ValueError("The brief is stale. Request fresh guidance.")
            for item in items:
                lesson = lessons[item["case"]]
                lesson["check_seconds"] = lesson.get("check_seconds", 0) + seconds / len(items)
                if item["result"] == "pending":
                    outcome = results.get(item["profile"])
                    item["result"] = {"passed": "passed", "failed": "blocked"}.get(outcome, "unavailable")
                result = item["result"]
                lesson["delivered"] += 1
                lesson["last_used"] = self.now().isoformat()
                if result == "unavailable":
                    continue
                lesson["checks"] += 1
                lesson[result] += 1
                if result == "passed":
                    lesson["applications"].setdefault(tree, lesson["last_used"])
                    if ticket and item["case"] in ticket[4]:
                        lesson["agent_links"].setdefault(tree, {"agent": ticket[2], "session": ticket[3]})
                    if lesson["state"] == "validated":
                        lesson["state"] = "applied"
                else:
                    if tree not in lesson.setdefault("blocked_trees", []):
                        lesson["blocked_trees"].append(tree)
                    lesson["applications"].pop(tree, None)
                    lesson["agent_links"].pop(tree, None)
            if ticket and any(item["result"] == "passed" and item["case"] in ticket[4] for item in items):
                self.tickets.pop(adoption, None)
            if items:
                await asyncio.to_thread(self.save, repo, lessons)
            return {"repo": repo, "items": items, "blocked": any(i["result"] != "passed" for i in items)}

    async def observe(self, repo: str, full: dict, history: list[dict], fetch: Any, inspect: bool, entries: list[dict] | None = None) -> None:
        """Bounded reads per poll. Never infer a fix from a failure aging out of the window."""
        decisions = await asyncio.to_thread(load_decisions, self.vault)
        current = await asyncio.to_thread(candidates, repo, full, history, decisions)
        saved = await asyncio.to_thread(self.read, repo)
        budget = int(self.config.get("reads_per_poll", 3))
        self.health.pop(repo, None)

        async def changed(head: str, base: str | None = None) -> dict | None:
            nonlocal budget
            if not inspect or not head or not re.fullmatch("[0-9a-f]{40}", head):
                return None
            if base and not re.fullmatch("[0-9a-f]{40}", base):
                return None
            key = (repo, head, base)
            if key in self.changes:
                return self.changes[key]
            if budget <= 0:
                return None
            budget -= 1
            url = f"compare/{base}...{head}" if base else f"commits/{head}"
            try:
                result = await fetch(f"repos/{repo}/{url}")
                if not isinstance(result.get("files"), list):
                    raise ValueError("No file list")
                paths, complete = _paths(result)
                info = {"files": paths, "complete": complete, **insights.diff_summary(result)}
                if len(self.changes) >= 256:
                    self.changes.pop(next(iter(self.changes)))
                self.changes[key] = info
                return info
            except Exception:
                self.health[repo] = "Could not read changed files. Check Contents access. Retrying on the next poll."
                return None

        folder = checkout.directory(self.vault, repo)
        if inspect and (folder / "approved.json").is_file():
            try:
                catalog = await asyncio.to_thread(checkout.catalog_at, folder, repo)
                await checkout.observe(folder, catalog, history, changed)
            except Exception:
                self.health[repo] = "Checkout receipt verification incomplete. Check the local catalog."

        # Exact failure signatures open review again even with no comparison budget.
        # One first attempt per commit. Never count re-runs, unrelated jobs or old backfills as wins.
        updates: list[tuple[str, int, str, str, str, str | None]] = []
        observations = {}
        completed = sorted((r for r in history if (r.get("status") == "completed" or r.get("local"))
                            and (r.get("created") or r.get("updated"))), key=lambda r: r.get("created") or r["updated"])
        for case, lesson in saved.items():
            if lesson["state"] == "retired":
                continue
            evidence = lesson["evidence"]
            seen = set(lesson["outcomes"])
            prior_runs = set(lesson["runs_seen"])
            aliases = set(lesson.get("aliases", []))
            for run in completed:
                if _moment(run.get("created") or run["updated"]) <= _moment(lesson["approved"]):
                    continue
                matches = run.get("name") == evidence["workflow"] and (
                    not evidence.get("workflow_id") or run.get("workflow_id") == evidence["workflow_id"])
                if not matches and not aliases:
                    continue
                failed = {identity(signature(run.get("name") or "", j)) for j in run.get("jobs") or []
                          if j.get("conclusion") == "failure"}
                repeated = (matches and case in failed) or bool(aliases & failed)
                if not matches and not repeated:
                    continue
                tree = None
                jobs = _same_job(run, evidence)
                run_id = str(run["id"])
                if repeated or any(j.get("conclusion") in ("success", "failure") for j in jobs):
                    if run_id not in prior_runs:
                        observations.setdefault((case, lesson["version"]), set()).add(run_id)
                if repeated:
                    rid = "failure:" + str(run["id"])
                    result = "repeat"
                else:
                    rid = run.get("head_sha")
                    if not rid or rid in seen or rid == evidence.get("head") or run.get("attempt") != 1:
                        continue
                    if not inspect or not jobs or not all(j.get("conclusion") == "success" for j in jobs):
                        continue
                    delta = await changed(run.get("head_sha"))
                    if not delta or not delta["complete"]:
                        continue
                    check = guard(lesson, delta["files"])
                    result = {"outside": "outside", "blocked": "miss", "passed": "unlinked"}[check]
                    tree = delta.get("tree")
                    applied = lesson["applications"].get(tree)
                    independent = lesson["profile"] == "paths" or any(
                        job.get("name") == lesson.get("ci_job") and job.get("conclusion") == "success"
                        and lesson.get("ci_step") in (job.get("successful_steps") or [])
                        for job in run.get("jobs") or []
                    )
                    if (independent and not run.get("local") and check == "passed" and applied
                            and _moment(applied) <= _moment(run["created"])
                            and tree not in lesson.get("verified_trees", [])):
                        result = "clean"
                        lesson.setdefault("verified_trees", []).append(tree)
                seen.add(rid)
                updates.append((case, lesson["version"], rid, result, run.get("url") or "", tree))
        for row in current.values():
            if not inspect:
                row["error"] = None
                continue
            delta = await changed(row["head"], row["base"])
            recovery = None
            if row["recovery_head"] and row["head"] and row["head"] != row["recovery_head"]:
                recovery = await changed(row["recovery_head"], row["head"])
            row["analysis"] = insights.diagnose(row, delta, recovery)
            if delta is not None:
                row.update(files=delta["files"][:20], truncated=not delta["complete"] or len(delta["files"]) > 20)
        if inspect:
            runs = replay.samples(history, int(self.config.get("replay_per_outcome", 8)))
            changes = {}
            for run in runs:
                sha = run["head_sha"]
                changes[sha] = await changed(sha)
            self.samples[repo], self.stats[repo] = await asyncio.to_thread(replay.prepare, runs, changes, entries or [])
        else:
            self.samples.pop(repo, None)
            self.stats.pop(repo, None)
        async with self.lock:
            for row in current.values():
                row["revision"] = identity(json.dumps(row, sort_keys=True))
            self.pending[repo] = current
            if not updates and not observations:
                return
            lessons = await asyncio.to_thread(self.read, repo)
            dirty = False
            for (case, version), ids in observations.items():
                lesson = lessons.get(case)
                if lesson and lesson["version"] == version and lesson["state"] != "retired":
                    lesson["runs_seen"] = sorted(set(lesson["runs_seen"]) | ids)
                    dirty = True
            for case, version, rid, result, url, tree in updates:
                lesson = lessons.get(case)
                if not lesson or lesson["version"] != version or lesson["state"] == "retired":
                    continue
                outcomes = lesson["outcomes"]
                if rid in outcomes:
                    continue
                dirty = True
                if result == "clean" and lesson["state"] == "reopened":
                    result = "unlinked"
                if result == "clean":
                    if tree not in lesson["applications"] or tree in lesson.get("verified_trees", []):
                        result = "unlinked"
                    else:
                        lesson.setdefault("verified_trees", []).append(tree)
                        link = lesson["agent_links"].get(tree)
                        if link:
                            counts = lesson["agent_verified"]
                            counts[link["agent"]] = counts.get(link["agent"], 0) + 1
                outcomes[rid] = result
                if lesson["state"] == "reopened" and result not in {"repeat", "miss"}:
                    continue
                if result == "outside":
                    continue
                if result == "unlinked":
                    continue
                lesson["last_used"] = self.now().isoformat()
                lesson["last_run"] = url
                if result in {"repeat", "miss"}:
                    lesson.update(state="reopened", reason=result)
                elif (list(outcomes.values()).count("clean") >= int(self.config.get("clean_runs", 5))
                      and lesson["delivered"] and lesson["passed"] and lesson["evidence"].get("baseline_failed")
                      and lesson["runs_seen"] and "repeat" not in outcomes.values()):
                    lesson["state"] = "effective"
                else:
                    lesson["state"] = "verified"
            if dirty:
                await asyncio.to_thread(self.save, repo, lessons)

    def match(self, items: list[dict], lessons: dict) -> None:
        """An exact reviewed lesson supersedes a fuzzy match for this signature only."""
        for item in items:
            key = identity(item["key"])
            lesson = lessons.get(key)
            if not lesson or not insights.active(lesson):
                lesson = next((v for v in lessons.values() if key in v.get("aliases", []) and insights.active(v)), None)
            if lesson and lesson["state"] not in {"reopened", "retired"}:
                item["recorded"] = {
                    "path": "Continuous Learning", "title": lesson["category"], "date": lesson["approved"][:10],
                    "cls": lesson["category"], "rule": lesson["rule"], "match": "Reviewed signature",
                    "before_first": lesson["approved"] < item["first"],
                }
