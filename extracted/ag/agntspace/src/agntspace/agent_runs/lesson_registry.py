"""Vault-owned, versioned lesson registry. Repository data never confers approval."""

from __future__ import annotations

import json
import re
import sqlite3
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from .prevention_runtime import digest

DOCUMENT_SCHEMA = """
CREATE TABLE IF NOT EXISTS publication_documents (
 repo TEXT NOT NULL, plan TEXT NOT NULL, actor TEXT NOT NULL, document_id TEXT NOT NULL,
 path TEXT NOT NULL, content_sha256 TEXT NOT NULL, approved TEXT DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(repo,plan,actor)
);
"""

SCHEMA = """
CREATE TABLE IF NOT EXISTS repositories (
 repo TEXT PRIMARY KEY, catalog TEXT, synced TEXT
);
CREATE TABLE IF NOT EXISTS received(repo TEXT PRIMARY KEY,oid TEXT NOT NULL,hashes TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS aliases(repo TEXT NOT NULL, alias TEXT NOT NULL, PRIMARY KEY(repo,alias));
CREATE TABLE IF NOT EXISTS lessons (
 repo TEXT NOT NULL, id TEXT NOT NULL, version INTEGER NOT NULL,
 body TEXT NOT NULL, PRIMARY KEY(repo,id)
);
CREATE TABLE IF NOT EXISTS publications (
 repo TEXT NOT NULL, plan TEXT NOT NULL, actor TEXT NOT NULL, approved TEXT DEFAULT CURRENT_TIMESTAMP,
 base TEXT NOT NULL, branch TEXT NOT NULL, commit_sha TEXT, url TEXT, PRIMARY KEY(repo,plan)
);
CREATE TABLE IF NOT EXISTS revisions (
 repo TEXT NOT NULL, id TEXT NOT NULL, version INTEGER NOT NULL,
 body TEXT NOT NULL, actor TEXT NOT NULL, changed TEXT DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(repo,id,version)
);
"""


def key(repo: str) -> str:
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError("Expected owner/repository")
    return repo.casefold()


def content(row: dict) -> dict:
    return {k: row[k] for k in ("title", "instruction")}


def validate_text(row: dict):
    for field, limit in (("title", 1000), ("instruction", 30000)):
        value = row.get(field)
        if not isinstance(value, str) or not value.strip() or len(value) > limit or "\x00" in value:
            raise ValueError(f"Invalid lesson {field}")


class LessonRegistry:
    def __init__(self, vault: Path):
        self.path = vault / "agntspace" / "system" / "lesson-loop" / "registry.sqlite3"

    @contextmanager
    def transaction(self, repo: str, *, preview=False):
        original = repo
        repo = key(repo)
        if not preview:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(
            ":memory:" if preview and not self.path.exists() else self.path, timeout=15
        )
        try:
            db.executescript(SCHEMA)
            if not preview:
                db.executescript(DOCUMENT_SCHEMA)
            db.execute("BEGIN IMMEDIATE")
            db.execute("INSERT OR IGNORE INTO repositories(repo) VALUES(?)", (repo,))
            yield Session(db, repo, original)
            if not preview:
                db.commit()
        finally:
            db.close()

    def received(self, repo: str, oid: str) -> bool:
        with self.transaction(repo, preview=True) as tx:
            return bool(
                tx.db.execute(
                    "SELECT 1 FROM received WHERE repo=? AND oid=?", (tx.repo, oid)
                ).fetchone()
            )

    def receive(self, repo: str, oid: str, text: str):
        """GitHub pulls are drafts. A different central value requires explicit reconciliation."""
        doc = json.loads(text)
        if (
            not isinstance(doc, dict)
            or doc.get("repo") != key(repo)
            or doc.get("format") != 1
            or not isinstance(doc.get("lessons"), list)
        ):
            raise ValueError("Invalid repository lesson mirror")
        with self.transaction(repo) as tx:
            previous = tx.db.execute(
                "SELECT oid,hashes FROM received WHERE repo=?", (tx.repo,)
            ).fetchone()
            if previous and previous[0] == oid:
                return
            last = json.loads(previous[1]) if previous else {}
            hashes = {}
            for item in doc["lessons"]:
                if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                    raise ValueError("Expected a lesson with an ID")
                uid = item["id"]
                if uid in hashes or not re.fullmatch(r"L-[a-f0-9]{20}|U-[a-f0-9]{32}", uid):
                    raise ValueError("Invalid lesson identity")
                validate_text(item)
                value = content(item)
                hashes[uid] = digest(value)
                if hashes[uid] == last.get(uid):
                    continue
                row = tx.get(uid)
                if not row:
                    if uid.startswith("L-"):
                        raise ValueError(
                            "Missing source record. Import the original catalog first."
                        )
                    row = dict(
                        id=uid, **value, source={"repo": repo}, origin="mirror", state="review"
                    )
                elif row["state"] == "retired" or content(row) == value:
                    continue
                elif row.get("incoming") and row["incoming"] != value:
                    raise ValueError(
                        "Resolve the pending source change before importing the mirror"
                    )
                elif digest(content(row)) == last.get(uid) and not row.get("incoming"):
                    row.update(value, state="review")
                else:
                    row["incoming"] = value
                tx.save(row, "github")
            tx.db.execute(
                "INSERT OR REPLACE INTO received VALUES(?,?,?)", (tx.repo, oid, json.dumps(hashes))
            )

    def aliases(self, repo):
        if not self.path.exists():
            return set()
        with self.transaction(repo, preview=True) as tx:
            return {
                r[0] for r in tx.db.execute("SELECT alias FROM aliases WHERE repo=?", (tx.repo,))
            }

    def ingest(self, repo: str, entries: list[dict]):
        with self.transaction(repo) as tx:
            return tx.native(entries)

    def import_catalog(self, catalog: dict, assessment: dict) -> dict:
        repo = catalog["repo"]
        if (
            catalog.get("format") not in (1, 2)
            or catalog["checksum"] != digest({k: v for k, v in catalog.items() if k != "checksum"})
            or assessment["repo"] != repo
            or assessment["revision"] != catalog["revision"]
        ):
            raise ValueError("Catalog or assessment mismatch")
        index = {r["id"]: r for r in assessment["lessons"]}
        rules = [r for r in catalog["rules"] if r["id"].startswith("L-")]
        if len(rules) != len(index) or {r["id"] for r in rules} != set(index):
            raise ValueError("Incomplete inventory")
        added = 0
        with self.transaction(repo) as tx:
            for alias in catalog.get("aliases", []):
                tx.db.execute("INSERT OR IGNORE INTO aliases VALUES(?,?)", (tx.repo, key(alias)))
            for rule in rules:
                uid = rule["id"]
                if key(rule["source"]["repo"]) != tx.repo or not re.fullmatch(
                    r"L-[a-f0-9]{20}", uid
                ):
                    raise ValueError("Unexpected lesson identity")
                prior = tx.get(uid)
                if prior and prior.get("original"):
                    continue
                meta = index[uid]
                row = dict(
                    id=uid,
                    title=rule["title"],
                    instruction=rule.get("reviewed_instruction") or rule["instruction"],
                    original=rule,
                    source=rule["source"],
                    canonical=meta["canonical"],
                    state=meta["state"],
                    origin="catalog",
                    base=digest(content(rule)),
                )
                if prior:
                    if prior.get("origin") != "repository" or prior.get("incoming"):
                        continue
                    row["version"] = prior["version"]
                    if prior["version"] > 1 or prior.get("base") != row["base"]:
                        row.update(**content(prior), state=prior["state"], base=prior["base"])
                tx.save(row, "catalog")
                added += 1
            tx.db.execute(
                "UPDATE repositories SET catalog=COALESCE(catalog,?) WHERE repo=?",
                (catalog["checksum"], tx.repo),
            )
        return dict(repo=repo, added=added, total=len(rules))

    def browse(self, repo: str, query: str = "", offset: int = 0, uid: str = "") -> dict:
        if not self.path.exists():
            if uid:
                raise ValueError("Unknown lesson")
            return dict(repo=repo, total=0, items=[], has_more=False, synced=None, conflicts=0)
        with self.transaction(repo, preview=True) as tx:
            if uid:
                row = tx.get(uid)
                if not row:
                    raise ValueError("Unknown lesson")
                versions = [
                    dict(version=v, actor=a, changed=t, **content(json.loads(b)))
                    for v, a, t, b in tx.db.execute(
                        "SELECT version,actor,changed,body FROM revisions WHERE repo=? AND id=? ORDER BY version DESC",
                        (tx.repo, uid),
                    )
                ]
                return dict(lesson=row, history=versions)
            all_rows = tx.all()
            rows = [
                r
                for r in all_rows
                if query.casefold() in json.dumps(r, ensure_ascii=False).casefold()
            ]
            rows.sort(key=lambda r: (not bool(r.get("incoming")), r["title"].casefold(), r["id"]))
            synced = tx.db.execute(
                "SELECT synced FROM repositories WHERE repo=?", (tx.repo,)
            ).fetchone()[0]
            return dict(
                repo=repo,
                total=len(rows),
                has_more=offset + 25 < len(rows),
                synced=synced,
                conflicts=sum(bool(r.get("incoming")) for r in all_rows),
                items=[
                    {k: v for k, v in r.items() if k not in ("original", "base")}
                    for r in rows[offset : offset + 25]
                ],
            )

    def edit(self, repo: str, uid: str, version: int, title: str, instruction: str) -> dict:
        with self.transaction(repo) as tx:
            row = (
                tx.get(uid)
                if uid
                else dict(id="U-" + uuid4().hex, version=0, source={"repo": repo}, origin="central")
            )
            if not row or row["version"] != version:
                raise ValueError("Lesson changed. Reload before saving.")
            if row.get("state") == "retired" and not row.get("incoming"):
                raise ValueError("Edit the canonical lesson instead.")
            row.update(title=title.strip(), instruction=instruction.strip(), state="review")
            row.pop("incoming", None)
            row["canonical"] = row["id"]
            return tx.save(row, "editor")


class Session:
    def __init__(self, db, repo, original):
        self.original = original
        self.repo, self.db = repo, db

    def get(self, uid):
        hit = self.db.execute(
            "SELECT body FROM lessons WHERE repo=? AND id=?", (self.repo, uid)
        ).fetchone()
        return json.loads(hit[0]) if hit else None

    def all(self):
        return [
            json.loads(b)
            for (b,) in self.db.execute(
                "SELECT body FROM lessons WHERE repo=? ORDER BY id", (self.repo,)
            )
        ]

    def save(self, row, actor):
        validate_text(row)
        row["version"] = row.get("version", 0) + 1
        args = (self.repo, row["id"], row["version"], json.dumps(row, ensure_ascii=False))
        self.db.execute("INSERT OR REPLACE INTO lessons VALUES(?,?,?,?)", args)
        self.db.execute(
            "INSERT INTO revisions(repo,id,version,body,actor) VALUES(?,?,?,?,?)", (*args, actor)
        )
        return row

    def native(self, entries: list[dict]) -> int:
        counts = Counter()
        changed = 0
        known = {r["id"]: r for r in self.all()}
        by_source = {
            (
                r["source"].get("path"),
                r["source"].get("date"),
                r.get("original", {}).get("title", r.get("native_title")),
                r["source"].get("occurrence"),
            ): r
            for r in known.values()
        }
        for entry in entries:
            title = entry["title"]
            if not title.strip():
                continue
            identity = entry["path"], entry["date"], title
            counts[identity] += 1
            position = counts[identity]
            row = by_source.get((*identity, position))
            value = (
                entry.get("rule")
                or entry.get("source_note")
                or "Review the source and document the preventive action. "
                + entry["text"].split("\n", 1)[-1].strip()[:650]
            )
            new = dict(title=title, instruction=value)
            fingerprint = digest(new)
            if row is None:
                uid = "L-" + digest([(self.original, *identity), position])[:20]
                if uid in known:
                    raise ValueError("Lesson identity collision")
                row = dict(
                    id=uid,
                    **new,
                    native_title=title,
                    source=dict(
                        repo=self.repo, path=entry["path"], date=entry["date"], occurrence=position
                    ),
                    state="review",
                    origin="repository",
                    base=fingerprint,
                )
            elif row.get("base") == fingerprint:
                continue
            else:
                if (
                    digest(content(row)) not in (row["base"], fingerprint)
                    or row.get("incoming")
                    or row["state"] == "retired"
                ):
                    if row.get("incoming") and row["incoming"] != new:
                        raise ValueError(
                            "Resolve the pending changes before importing another version"
                        )
                    if row["state"] == "retired":
                        row.update(state="review", canonical=row["id"])
                    row["incoming"] = new
                else:
                    row.update(new, state="review")
                row["base"] = fingerprint
            self.save(row, "source")
            changed += 1
        return changed
