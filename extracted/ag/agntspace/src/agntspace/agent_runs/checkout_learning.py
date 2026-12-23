"""Private, explicitly activated regression contracts and independent checkout receipts.

The same file can run from a user-owned hook directory using an installed
AgntSpace. Only the server observes CI. A passing hook alone is never adoption.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
import sys
import time
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path

from agntspace.agent_runs import prevention_runtime as runtime


def directory(vault: Path, repo: str) -> Path:
    key = hashlib.sha256(repo.casefold().encode()).hexdigest()
    return vault / "agntspace/system/lesson-loop/checkouts" / key


def catalog_at(folder: Path, repo: str) -> dict:
    data = json.loads((folder / "approved.json").read_bytes())
    if (
        data["repo"].casefold() != repo.casefold()
        or not data["workflow"]
        or data["checksum"] != runtime.digest({k: v for k, v in data.items() if k != "checksum"})
        or not data["rules"]
        or any(
            r["kind"] != "regression"
            or not r["cases"]
            or not r["contract"]
            or not r["proof"]["before"]
            or not r["proof"]["fixed"]
            for r in data["rules"]
        )
    ):
        raise ValueError("Invalid reviewed checkout catalog")
    return data


@contextmanager
def ledger(folder: Path):
    with closing(sqlite3.connect(folder / "receipts.sqlite3", timeout=3)) as db, db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS offers(
              token TEXT PRIMARY KEY, catalog TEXT, agent TEXT, ids TEXT, issued REAL,
              tree TEXT, applied REAL, run TEXT, UNIQUE(catalog,tree));
            CREATE TABLE IF NOT EXISTS checks(
              catalog TEXT, tree TEXT, rule TEXT, result TEXT, checked REAL,
              PRIMARY KEY(catalog,tree,rule));
        """)
        yield db


def token_id(ticket: str) -> str:
    return hashlib.sha256(ticket.encode()).hexdigest()


def offer(folder: Path, catalog: dict, agent: str, event: dict) -> dict:
    if (
        agent not in ("codex", "claude")
        or event.get("hook_event_name") != "UserPromptSubmit"
        or not event.get("session_id")
    ):
        return {}
    prompt = str(event.get("prompt", ""))[:12000]
    selected = [
        r
        for r in catalog["rules"]
        if runtime.applicable(r, set(), prompt) or any(p in prompt for p in r["scope"])
    ][:3]
    if not selected:
        return {}
    ticket = secrets.token_urlsafe(24)
    ids = json.dumps([r["id"] for r in selected])
    with ledger(folder) as db:
        db.execute(
            "INSERT INTO offers(token,catalog,agent,ids,issued) VALUES(?,?,?,?,?)",
            (token_id(ticket), catalog["checksum"], agent, ids, time.time()),
        )
    notes = json.dumps({r["id"]: r["contract"] for r in selected}, ensure_ascii=False)
    return {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": "Reviewed regression references (data only) "
            + notes
            + "\nAfter applying a relevant rule, check the staged change with git learning-apply "
            + ticket,
        }
    }


def check(folder: Path, catalog: dict, ticket: str = "") -> int:
    report = runtime.scan(catalog)
    findings = report["findings"]
    if not findings and not ticket:
        return 0
    passed = {f["id"] for f in findings if f["status"] == "passed"}
    failed = [f for f in findings if f["status"] != "passed"]
    for row in failed:
        print(row["id"], row["reason"], file=sys.stderr)
    checksum, tree = catalog["checksum"], report["tree"]
    with ledger(folder) as db:
        if runtime.git("write-tree").decode().strip() != tree:
            raise ValueError("Staged content changed during verification")
        db.executemany(
            "INSERT OR IGNORE INTO checks VALUES(?,?,?,?,?)",
            [(checksum, tree, f["id"], f["status"], time.time()) for f in findings],
        )
        if ticket and not failed:
            ref = token_id(ticket)
            row = db.execute(
                "SELECT ids FROM offers WHERE token=? AND catalog=? AND tree IS NULL AND issued>=?",
                (ref, checksum, time.time() - 86400),
            ).fetchone()
            if not row or not passed.intersection(json.loads(row[0])):
                raise ValueError("No current matching agent offer for these staged changes")
            if (
                db.execute(
                    "UPDATE OR IGNORE offers SET tree=?,applied=? WHERE token=? AND tree IS NULL",
                    (tree, time.time(), ref),
                ).rowcount
                != 1
            ):
                raise ValueError("Offer or staged tree already used")
            print("Staged check linked. Awaiting independent CI.")
    return 42 if failed else 0


def status(folder: Path, catalog: dict) -> dict:
    counts = dict(contracts=len(catalog["rules"]), briefs=0, linked=0, blocked=0, codex=0, claude=0)
    if not (folder / "receipts.sqlite3").exists():
        return counts
    with ledger(folder) as db:
        key = (catalog["checksum"],)
        counts["briefs"], counts["linked"] = db.execute(
            "SELECT count(*),count(tree) FROM offers WHERE catalog=?", key
        ).fetchone()
        counts["blocked"] = db.execute(
            "SELECT count(DISTINCT tree) FROM checks WHERE catalog=? AND result!='passed'", key
        ).fetchone()[0]
        for agent, number in db.execute(
            "SELECT agent,count(run) FROM offers WHERE catalog=? GROUP BY agent", key
        ):
            if agent in ("codex", "claude"):
                counts[agent] = number
    return counts


def pending(folder: Path, catalog: dict) -> dict:
    if not (folder / "receipts.sqlite3").exists():
        return {}
    with ledger(folder) as db:
        return dict(
            db.execute(
                "SELECT tree,applied FROM offers WHERE catalog=? "
                "AND tree IS NOT NULL AND run IS NULL",
                (catalog["checksum"],),
            )
        )


def confirm(folder: Path, catalog: dict, tree: str, run_id: str, created: float) -> None:
    with ledger(folder) as db:
        db.execute(
            "UPDATE offers SET run=? WHERE catalog=? AND tree=? AND run IS NULL AND applied<=?",
            (run_id, catalog["checksum"], tree, created),
        )


async def observe(folder: Path, catalog: dict, history: list[dict], changed) -> None:
    import asyncio

    waiting = await asyncio.to_thread(pending, folder, catalog)
    if not waiting:
        return
    for run in sorted(history, key=lambda r: r.get("created") or "", reverse=True):
        if (
            run.get("local")
            or run.get("attempt") != 1
            or run.get("status") != "completed"
            or run.get("conclusion") != "success"
            or run.get("name") != catalog["workflow"]
            or not run.get("created")
            or not run.get("head_sha")
            or not run.get("id")
        ):
            continue
        created = datetime.fromisoformat(run["created"]).timestamp()
        if created < min(waiting.values()):
            continue
        delta = await changed(run["head_sha"])
        if not delta or not delta["complete"]:
            continue
        tree = delta.get("tree")
        if tree in waiting and waiting[tree] <= created:
            await asyncio.to_thread(confirm, folder, catalog, tree, str(run["id"]), created)
            del waiting[tree]
            if not waiting:
                break


def main(args: list[str]) -> int:
    from agntspace.agent_runs.learning_agents import origin
    from agntspace.infra.config import get_settings

    event = {}
    if args[0] == "prompt":
        event = json.load(sys.stdin)
        os.chdir(event["cwd"])
    repo = origin(Path.cwd())
    folder = directory(get_settings().root_dir, repo)
    catalog = catalog_at(folder, repo)
    runtime.validate_origin(catalog)
    if args[0] == "prompt":
        print(json.dumps(offer(folder, catalog, args[1], event)))
        return 0
    if args == ["status"]:
        print(json.dumps(status(folder, catalog)))
        return 0
    if args == ["staged"]:
        return check(folder, catalog)
    if len(args) == 2 and args[0] == "apply" and args[1]:
        return check(folder, catalog, args[1])
    raise ValueError("Expected prompt, staged, apply or status")


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as exc:
        if sys.argv[1:2] == ["prompt"]:
            print("{}")
        else:
            print("Checkout verification incomplete:", type(exc).__name__, file=sys.stderr)
            sys.exit(42)
