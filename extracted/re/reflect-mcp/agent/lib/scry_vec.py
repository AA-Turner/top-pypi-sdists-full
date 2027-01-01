# @scry.entry
# id: code.scry-vec-sidecar~2f0ae7e1
# kind: code
# status: active
# weight: 0.7
# tags: ["scope:runtime", "runtime", "topic:scry-vec", "scry-vec", "topic:vector-search", "vector-search", "embedding", "bge-small", "scry"]
# summary: >
#   Vector search sidecar for scry marker text: embeds each marked document (summary,
#   rationale, applies, seeded questions) with the local bge-small-en-v1.5 ONNX model into
#   agent/runtime/state/scry-vec.db, syncs by content hash (resumable, one batch per commit,
#   flock against overlap), and ranks by cosine with numpy, deduplicated by path, fused with
#   scry's file-index keyword search by weighted reciprocal rank (k=60). scry project.db is
#   opened read-only. Also: scry-vec, vector index, semantic search, bge-small, fastembed,
#   hybrid search, RRF, sync_due, search(q, k), vocabulary gap, sqlite no sqlite-vec, numpy cosine.
# rationale: >
#   Keyword search over scry misses needs described in other words than the document uses;
#   the embedding test found the source in the top 10 for 18 of 30 such questions against 9
#   for scry_grep. This module is the local, free way to search by meaning.
# applies: >
#   changing scry-vec sync or search, tuning the fusion weights, adding the sidecar to a query tool, debugging a stale vector index, rebuilding scry-vec.db
# seeded_questions:
#   - "How does reflect search scry by meaning?"
#   - "scry-vec.db schema and sync"
#   - "How are vector and keyword results fused?"
#   - "scry_vec.search fusion weights"
#   - "Why no sqlite-vec?"
# depends_on:
#   - "code.scry-bench-embed-gap~6b516609"
# @scry.entry.end
"""Vector search sidecar for scry marker text.

A derived index: one 384-float32 embedding per marked scry document, in
`agent/runtime/state/scry-vec.db`. The model is the local
BAAI/bge-small-en-v1.5 ONNX file run by fastembed on the CPU. scry's
`project.db` is opened read-only and never written. Deleting
`scry-vec.db` loses nothing; `sync` rebuilds it.

Search ranks by cosine similarity with a numpy matrix product (no
sqlite-vec: 20k vectors is about 32 MB) and fuses the vector ranking with
a keyword ranking over scry's file index by reciprocal rank.
"""
from __future__ import annotations

import fcntl
import hashlib
import os
import re
import signal
import sqlite3
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Protocol

import numpy as np

MODEL = "BAAI/bge-small-en-v1.5"
DIM = 384
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
RRF_K = 60
FUSE_DEPTH = 20
BATCH = 64
SYNC_INTERVAL_S = 600

_STOP = set("""a an and are as at be but by can for from has have how if in into
is it its not of on or so that the their then there these this to was were what
when where which who why will with would you your i my do does did should could
about after before over under again between""".split())


class Embedder(Protocol):
    def embed_docs(self, texts: list[str]) -> np.ndarray: ...
    def embed_query(self, text: str) -> np.ndarray: ...


class FastEmbedder:
    """The real model. Imported lazily so tests and `status` never load it."""

    def __init__(self, cache_dir: Path | None = None) -> None:
        self._cache = cache_dir or model_dir()
        self._m = None

    def _model(self):
        if self._m is None:
            from fastembed import TextEmbedding  # noqa: PLC0415
            self._m = TextEmbedding(MODEL, cache_dir=str(self._cache),
                                    max_length=512)
        return self._m

    def embed_docs(self, texts: list[str]) -> np.ndarray:
        return np.array(list(self._model().embed(texts, batch_size=BATCH)),
                        dtype=np.float32)

    def embed_query(self, text: str) -> np.ndarray:
        v = list(self._model().embed([QUERY_PREFIX + text]))[0]
        return np.asarray(v, dtype=np.float32)


# ── paths ────────────────────────────────────────────────────────────────

def shared_root(root: Path | None = None) -> Path:
    """The shared checkout: from a worktree, the repo that owns it."""
    if root is None:
        from agent.lib.root import resolve_project_root  # noqa: PLC0415
        root = resolve_project_root()
    git = Path(root) / ".git"
    if git.is_file():
        m = re.match(r"gitdir:\s*(.+)", git.read_text().strip())
        if m:
            return Path(m.group(1)).resolve().parents[1].parent
    return Path(root)


def state_dir(root: Path | None = None) -> Path:
    env = os.environ.get("REFLECT_SCRY_VEC_DIR", "").strip()
    return Path(env) if env else shared_root(root) / "agent" / "runtime" / "state"


def vec_db_path(root: Path | None = None) -> Path:
    return state_dir(root) / "scry-vec.db"


def model_dir(root: Path | None = None) -> Path:
    return state_dir(root) / "scry-vec-model"


def scry_db_path(root: Path | None = None) -> Path:
    env = os.environ.get("REFLECT_SCRY_DB", "").strip()
    return Path(env) if env else shared_root(root) / ".scry" / "data" / "project.db"


def open_scry(path: Path | None = None) -> sqlite3.Connection:
    """scry's project.db, read-only."""
    c = sqlite3.connect(f"file:{path or scry_db_path()}?mode=ro", uri=True,
                        timeout=30)
    return c


# ── corpus ───────────────────────────────────────────────────────────────

@dataclass
class Doc:
    id: str
    path: str
    text: str
    hash: str = field(default="")


def text_hash(text: str) -> str:
    return hashlib.sha256((MODEL + "\n" + text).encode()).hexdigest()[:32]


def corpus(scry: sqlite3.Connection) -> list[Doc]:
    """One text per marked document: summary, rationale, applies and seeded
    questions (the text the embedding test used)."""
    qs: dict[str, list[str]] = defaultdict(list)
    for d, q in scry.execute("SELECT doc_id, question FROM "
                             "scry__doc_seeded_question ORDER BY doc_id, ordinal"):
        qs[d].append(q)
    docs = []
    for i, p, s, r, a in scry.execute(
            "SELECT id, current_path, summary, rationale, applies FROM scry__doc "
            "WHERE current_path IS NOT NULL AND missing_since IS NULL"):
        t = "\n".join(x for x in [s, r, a, "\n".join(qs.get(i, []))] if x)
        if not t.strip():
            t = re.sub(r"[._~-]+", " ", i)
        docs.append(Doc(i, p, t, text_hash(t)))
    return docs


# ── the index ────────────────────────────────────────────────────────────

def open_vec(path: Path | None = None) -> sqlite3.Connection:
    path = path or vec_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(path), timeout=30)
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA synchronous=NORMAL")
    c.executescript(
        "CREATE TABLE IF NOT EXISTS docs (id TEXT PRIMARY KEY, path TEXT NOT NULL,"
        " content_hash TEXT NOT NULL, embedding BLOB NOT NULL, embedded_at REAL);"
        "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);")
    row = c.execute("SELECT value FROM meta WHERE key='model'").fetchone()
    if row and row[0] != f"{MODEL}:{DIM}":  # another model: the rows are stale
        c.execute("DELETE FROM docs")
        c.execute("DELETE FROM meta")
    c.execute("INSERT OR REPLACE INTO meta VALUES ('model', ?)", (f"{MODEL}:{DIM}",))
    c.commit()
    return c


def _meta(c: sqlite3.Connection, key: str, default: str | None = None) -> str | None:
    row = c.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return row[0] if row else default


def _set_meta(c: sqlite3.Connection, key: str, value: str) -> None:
    c.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (key, value))


def diff(vec: sqlite3.Connection, docs: list[Doc]) -> tuple[list[Doc], list[str], list[Doc]]:
    """(to embed: new or changed, ids to drop, unchanged docs whose path moved)."""
    have = {i: (h, p) for i, h, p in
            vec.execute("SELECT id, content_hash, path FROM docs")}
    ids = {d.id for d in docs}
    todo = [d for d in docs if d.id not in have or have[d.id][0] != d.hash]
    gone = [i for i in have if i not in ids]
    moved = [d for d in docs if d.id in have and have[d.id][0] == d.hash
             and have[d.id][1] != d.path]
    return todo, gone, moved


@dataclass
class SyncResult:
    embedded: int = 0
    dropped: int = 0
    moved: int = 0
    total: int = 0
    remaining: int = 0
    skipped_locked: bool = False
    interrupted: bool = False


def sync(embedder: Embedder, *, scry: sqlite3.Connection | None = None,
         vec_path: Path | None = None, batch: int = BATCH,
         max_seconds: float | None = None, limit: int | None = None,
         progress: Callable[[int, int, float], None] | None = None) -> SyncResult:
    """Embed new and changed documents, drop deleted ones. Each batch is
    committed, so an interrupt (or `max_seconds`, or `limit`) loses at most
    the batch in flight and the next run continues where this one stopped."""
    vp = vec_path or vec_db_path()
    vp.parent.mkdir(parents=True, exist_ok=True)
    lock = open(vp.parent / (vp.name + ".sync.lock"), "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return SyncResult(skipped_locked=True)
    stop = {"flag": False}
    old = {}
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            old[sig] = signal.signal(sig, lambda *_: stop.update(flag=True))
        except ValueError:  # not the main thread
            pass
    own_scry = scry is None
    scry = scry or open_scry()
    vec = open_vec(vp)
    try:
        docs = corpus(scry)
        todo, gone, moved = diff(vec, docs)
        res = SyncResult(total=len(docs))
        if gone:
            vec.executemany("DELETE FROM docs WHERE id=?", [(i,) for i in gone])
            res.dropped = len(gone)
        for d in moved:
            vec.execute("UPDATE docs SET path=? WHERE id=?", (d.path, d.id))
        res.moved = len(moved)
        vec.commit()
        if limit is not None:
            todo_run = todo[:limit]
        else:
            todo_run = todo
        t0 = time.time()
        for n in range(0, len(todo_run), batch):
            if stop["flag"] or (max_seconds and time.time() - t0 > max_seconds):
                res.interrupted = stop["flag"]
                break
            chunk = todo_run[n:n + batch]
            E = embedder.embed_docs([d.text for d in chunk])
            now = time.time()
            vec.executemany(
                "INSERT OR REPLACE INTO docs (id, path, content_hash, embedding, embedded_at)"
                " VALUES (?,?,?,?,?)",
                [(d.id, d.path, d.hash, np.asarray(E[j], dtype=np.float32).tobytes(), now)
                 for j, d in enumerate(chunk)])
            vec.commit()
            res.embedded += len(chunk)
            if progress:
                progress(res.embedded, len(todo_run), time.time() - t0)
        res.remaining = len(todo) - res.embedded
        if res.remaining == 0:
            _set_meta(vec, "first_build_complete", "1")
        _set_meta(vec, "last_sync", str(time.time()))
        vec.commit()
        return res
    finally:
        vec.close()
        if own_scry:
            scry.close()
        for sig, h in old.items():
            signal.signal(sig, h)
        lock.close()


# ── search ───────────────────────────────────────────────────────────────

def load_index(vec: sqlite3.Connection) -> tuple[list[str], list[str], np.ndarray]:
    rows = vec.execute("SELECT id, path, embedding FROM docs ORDER BY id").fetchall()
    if not rows:
        return [], [], np.zeros((0, DIM), dtype=np.float32)
    M = np.stack([np.frombuffer(r[2], dtype=np.float32) for r in rows])
    M = M / np.maximum(np.linalg.norm(M, axis=1, keepdims=True), 1e-9)
    return [r[0] for r in rows], [r[1] for r in rows], M


def rank_vectors(qv: np.ndarray, paths: list[str], M: np.ndarray,
                 n: int = 200) -> list[str]:
    """Paths by cosine similarity, best first, one entry per path."""
    qv = qv / max(float(np.linalg.norm(qv)), 1e-9)
    order = np.argsort(-(M @ qv))
    out, seen = [], set()
    for j in order:
        p = paths[j]
        if p in seen:
            continue
        seen.add(p)
        out.append(p)
        if len(out) >= n:
            break
    return out


def question_terms(q: str, n: int = 8) -> list[str]:
    out: list[str] = []
    for w in re.findall(r"[a-z0-9]+", q.lower()):
        if len(w) > 3 and w not in _STOP and w not in out:
            out.append(w)
    return out[:n]


def keyword_hits(scry: sqlite3.Connection, terms: Iterable[str],
                 limit: int = FUSE_DEPTH) -> list[str]:
    """scry_grep's ranking: FTS5 over scry__file_fts, bm25, prefix OR of terms."""
    fts = " OR ".join('"%s"*' % t.replace('"', "") for t in terms if t.strip())
    if not fts:
        return []
    try:
        return [r[0] for r in scry.execute(
            "SELECT path FROM scry__file_fts WHERE scry__file_fts MATCH ? "
            "ORDER BY bm25(scry__file_fts, 1.0, 1.0) LIMIT ?", (fts, limit))]
    except sqlite3.Error:
        return []


def fuse(vec_paths: list[str], kw_paths: list[str], *, vec_weight: float = 1.0,
         kw_weight: float = 1.0, rrf_k: int = RRF_K,
         depth: int = FUSE_DEPTH) -> list[str]:
    """Weighted reciprocal rank fusion of the top `depth` of each list."""
    f: dict[str, float] = defaultdict(float)
    for w, lst in ((vec_weight, vec_paths[:depth]), (kw_weight, kw_paths[:depth])):
        for k, p in enumerate(lst):
            f[p] += w / (rrf_k + k + 1)
    return sorted(f, key=lambda p: -f[p])


def search(q: str, k: int = 10, *, embedder: Embedder | None = None,
           vector_only: bool = False, vec_weight: float = 1.0,
           kw_weight: float = 1.0, terms: list[str] | None = None,
           vec_path: Path | None = None, scry: sqlite3.Connection | None = None
           ) -> list[str]:
    """Top `k` paths for a question: vectors fused with keywords."""
    vec = open_vec(vec_path)
    try:
        _, paths, M = load_index(vec)
    finally:
        vec.close()
    qv = (embedder or FastEmbedder()).embed_query(q)
    vp = rank_vectors(qv, paths, M)
    if vector_only:
        return vp[:k]
    own = scry is None
    scry = scry or open_scry()
    try:
        kp = keyword_hits(scry, terms if terms is not None else question_terms(q))
    finally:
        if own:
            scry.close()
    return fuse(vp, kp, vec_weight=vec_weight, kw_weight=kw_weight)[:k]


def status(*, scry: sqlite3.Connection | None = None,
           vec_path: Path | None = None) -> dict:
    vp = vec_path or vec_db_path()
    out: dict = {"path": str(vp), "exists": vp.exists()}
    if not vp.exists():
        return out
    own = scry is None
    scry = scry or open_scry()
    vec = open_vec(vp)
    try:
        todo, gone, moved = diff(vec, corpus(scry))
        out.update(
            rows=vec.execute("SELECT COUNT(*) FROM docs").fetchone()[0],
            pending_embed=len(todo), pending_drop=len(gone),
            pending_path_update=len(moved), model=_meta(vec, "model"),
            first_build_complete=_meta(vec, "first_build_complete") == "1",
            last_sync=_meta(vec, "last_sync"), size_bytes=vp.stat().st_size)
    finally:
        vec.close()
        if own:
            scry.close()
    return out


def sync_due(root: Path | None = None, now: float | None = None) -> bool:
    """True when the first build has finished and the last sync is older
    than SYNC_INTERVAL_S. The dispatcher uses this to start a sync round."""
    vp = vec_db_path(root)
    if not vp.exists():
        return False
    try:
        c = sqlite3.connect(f"file:{vp}?mode=ro", uri=True, timeout=5)
        try:
            if _meta(c, "first_build_complete") != "1":
                return False
            last = float(_meta(c, "last_sync", "0") or 0)
        finally:
            c.close()
    except (sqlite3.Error, ValueError):
        return False
    return (now if now is not None else time.time()) - last >= SYNC_INTERVAL_S
