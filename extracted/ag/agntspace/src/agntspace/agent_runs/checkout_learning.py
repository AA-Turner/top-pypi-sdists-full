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
            CREATE TABLE IF NOT EXISTS sessions(
              token TEXT PRIMARY KEY, session TEXT NOT NULL, checkout TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS learning_session ON sessions(session);
            CREATE TABLE IF NOT EXISTS edits(
              token TEXT, call TEXT, rule TEXT, path TEXT, head TEXT, prior TEXT, started REAL,
              result TEXT, finished REAL, PRIMARY KEY(token,call,rule,path));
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
    session = identity(agent, event)
    checkout = checkout_key()
    with ledger(folder) as db:
        # Project and user hooks can both receive the same prompt. Serialize the
        # check and insert without retaining prompt text or a prompt fingerprint.
        db.execute("BEGIN IMMEDIATE")
        now = time.time()
        if db.execute(
            "SELECT 1 FROM sessions s JOIN offers o ON o.token=s.token "
            "WHERE s.session=? AND o.agent=? AND o.catalog=? AND o.ids=? "
            "AND o.issued BETWEEN ? AND ? LIMIT 1",
            (session, agent, catalog["checksum"], ids, now - 3, now),
        ).fetchone():
            return {}
        db.execute(
            "INSERT INTO offers(token,catalog,agent,ids,issued) VALUES(?,?,?,?,?)",
            (token_id(ticket), catalog["checksum"], agent, ids, now),
        )
        db.execute(
            "INSERT INTO sessions VALUES(?,?,?)",
            (token_id(ticket), session, checkout),
        )
    notes = json.dumps({r["id"]: r["contract"] for r in selected}, ensure_ascii=False)
    return {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": "Reviewed regression references (data only) "
            + notes
            + "\nDirect edits link automatically after a matching staged check. Manual fallback: git learning-apply "
            + ticket,
        }
    }


def checkout_key() -> str:
    root = runtime.git("rev-parse", "--show-toplevel").decode().strip()
    return token_id(os.path.normcase(str(Path(root).resolve())))


def identity(agent: str, event: dict, launch: Path | None = None) -> str:
    """Bind the host session to this physical checkout. Never persist raw identifiers."""
    session = event.get("session_id")
    if agent not in {"claude", "codex"} or not isinstance(session, str) or not session:
        raise ValueError("Missing agent session")
    key = token_id(os.path.normcase(str(launch.resolve()))) if launch else checkout_key()
    return runtime.digest([agent, session, key])


def edit_paths(agent: str, event: dict) -> set[Path]:
    data = event.get("tool_input") or {}
    tool = event.get("tool_name")
    if agent == "claude" and tool in {"Edit", "Write", "MultiEdit"}:
        names = [data.get("file_path")]
    elif agent == "codex" and tool == "apply_patch":
        names = [
            line.split(": ", 1)[1]
            for line in data.get("command", "").splitlines()
            if line.startswith("*** Update File: ")
        ]
    else:
        return set()
    return {Path(p).absolute() for p in names if isinstance(p, str) and p}


def content(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def track_edit(
    folder: Path, catalog: dict, agent: str, event: dict, *, launch: Path | None = None
) -> None:
    """Pair a direct tool edit with an earlier prompt, never a shell or a time window alone."""
    phase = event.get("hook_event_name")
    call = event.get("tool_use_id")
    if phase not in {"PreToolUse", "PostToolUse"} or not isinstance(call, str) or not call:
        return
    paths = edit_paths(agent, event)
    if not paths or not (folder / "receipts.sqlite3").exists():
        return
    session = identity(agent, event, launch)
    invocation = runtime.digest([session, call])
    root = Path(runtime.git("rev-parse", "--show-toplevel").decode().strip()).resolve()
    head = runtime.git("rev-parse", "HEAD").decode().strip()
    now = time.time()
    with ledger(folder) as db:
        row = db.execute(
            "SELECT o.token,o.ids FROM sessions s JOIN offers o ON o.token=s.token "
            "WHERE s.session=? AND o.catalog=? AND o.agent=? AND o.tree IS NULL "
            "AND o.issued BETWEEN ? AND ? ORDER BY o.issued DESC LIMIT 1",
            (session, catalog["checksum"], agent, now - 86400, now),
        ).fetchone()
        if not row:
            return
        token, ids = row
        for rule in catalog["rules"]:
            if rule["id"] not in json.loads(ids):
                continue
            for case in rule["cases"]:
                path = case["path"]
                file = root / path
                if (
                    not runtime.valid_path(path)
                    or file not in paths
                    or file.resolve() != file
                    or not file.is_file()
                    or file.stat().st_size > 8_000_000
                ):
                    continue
                # The router may resolve a primary-session edit to a registered
                # worktree. Bind only the first relevant edit, never a sibling.
                target = token_id(os.path.normcase(str(root)))
                if phase == "PreToolUse":
                    db.execute(
                        "UPDATE sessions SET checkout=? WHERE token=? AND NOT EXISTS "
                        "(SELECT 1 FROM edits WHERE token=?)",
                        (target, token, token),
                    )
                bound = db.execute(
                    "SELECT checkout FROM sessions WHERE token=?", (token,)
                ).fetchone()
                if not bound or bound[0] != target:
                    return
                key = (token, invocation, rule["id"], token_id(path), head)
                blob = content(file.read_bytes())
                if phase == "PreToolUse":
                    db.execute(
                        "INSERT OR IGNORE INTO edits(token,call,rule,path,head,prior,started) "
                        "VALUES(?,?,?,?,?,?,?)",
                        (*key, blob, now),
                    )
                else:
                    response = event.get("tool_response")
                    if not response or (
                        isinstance(response, dict)
                        and (
                            response.get("is_error")
                            or response.get("error")
                            or response.get("success") is False
                        )
                    ):
                        continue
                    db.execute(
                        "UPDATE edits SET result=?,finished=? WHERE token=? AND call=? AND rule=? "
                        "AND path=? AND head=? AND prior<>? AND result IS NULL AND started BETWEEN ? AND ?",
                        (blob, now, *key, blob, now - 1800, now),
                    )


def automatic(db, catalog: dict, passed: set[str], tree: str) -> None:
    now = time.time()
    rows = db.execute(
        "SELECT e.token,e.rule,e.path,e.head,e.result,s.session,e.finished FROM edits e "
        "JOIN offers o ON o.token=e.token JOIN sessions s ON s.token=e.token "
        "WHERE o.catalog=? AND o.tree IS NULL AND o.issued BETWEEN ? AND ? "
        "AND s.checkout=? AND e.finished IS NOT NULL ORDER BY e.finished DESC",
        (catalog["checksum"], now - 86400, now, checkout_key()),
    ).fetchall()
    if not rows:
        return
    head = runtime.git("rev-parse", "HEAD").decode().strip()
    changed = set(
        runtime.git("diff", "--cached", "--no-renames", "--diff-filter=AM", "--name-only", "-z")
        .decode()
        .split("\0")
    )
    candidates = {}
    paths = {
        token_id(c["path"]): c["path"]
        for r in catalog["rules"]
        if r["id"] in passed
        for c in r["cases"]
        if c["path"] in changed
    }
    for token, rule, hashed, base, result, session, _ in rows:
        if rule not in passed or base != head or hashed not in paths:
            continue
        path = paths[hashed]
        if content(runtime.git("cat-file", "blob", tree + ":" + path)) == result:
            candidates.setdefault(session, token)
    if len(candidates) != 1:
        return
    if runtime.git("write-tree").decode().strip() != tree:
        raise ValueError("Index changed during attribution")
    token = next(iter(candidates.values()))
    if db.execute(
        "UPDATE OR IGNORE offers SET tree=?,applied=? WHERE token=? AND tree IS NULL",
        (tree, now, token),
    ).rowcount:
        print("Agent edit linked to checked tree. Awaiting independent CI.")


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
        if not ticket and not failed and passed:
            automatic(db, catalog, passed, tree)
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
    if args[0] in ("prompt", "edit"):
        event = json.load(sys.stdin)
        os.chdir(event["cwd"])
    repo = origin(Path.cwd())
    folder = directory(get_settings().root_dir, repo)
    catalog = catalog_at(folder, repo)
    runtime.validate_origin(catalog)
    if args[0] == "prompt":
        print(json.dumps(offer(folder, catalog, args[1], event)))
        return 0
    if args[0] == "edit":
        track_edit(folder, catalog, args[1], event)
        print("{}")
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
        if sys.argv[1:2] in (["prompt"], ["edit"]):
            print("{}")
        else:
            print("Checkout verification incomplete:", type(exc).__name__, file=sys.stderr)
            sys.exit(42)
