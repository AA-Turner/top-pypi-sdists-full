"""Stage 300 tests: pure-FASM binary SQLite3 Format 3 `.db` reader/writer, WAL overlay,
multi-page & overflow B-trees, auto/explicit indexes, OS-level `LockFileEx`/`flock`
transactional locking, legacy JSON fallback, and Linux64 ELF64 cross-compile.
"""

from __future__ import annotations

import os
import shutil
import sqlite3 as py_sqlite3
import subprocess
import time
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()

USER_NEXUS_DB = Path(r"C:\proekts\browser\nexus_mail.db")
USER_SO_DB = Path(r"C:\proekts\browser\stackoverflow_data.db")
USER_FINFLOW_DB = Path(r"C:\proekts\best_pygame\finflow_accounting.db")
USER_AETHER_DB = Path(r"C:\proekts\browser\aether_cms.db")


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
    timeout: int = 30,
) -> subprocess.CompletedProcess[str]:
    entry = tmp_path / f"{name}.py"
    exe = tmp_path / f"{name}.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout,
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage300_bidirectional_cpython_interop_win64(tmp_path: Path) -> None:
    db_path = tmp_path / "interop.db"
    long_text = "Привет мир! " * 500  # > 5 KB -> overflow page chain

    con = py_sqlite3.connect(str(db_path))
    con.executescript(
        """
        CREATE TABLE kv (
            k TEXT PRIMARY KEY,
            v TEXT NOT NULL
        );
        CREATE TABLE items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            score REAL NOT NULL,
            note TEXT,
            tag TEXT NOT NULL,
            UNIQUE (tag, score)
        );
        CREATE INDEX idx_items_score ON items (score DESC, code ASC);
        """
    )
    con.execute("INSERT INTO kv (k, v) VALUES (?, ?)", ("lang", "Русский"))
    con.execute("INSERT INTO kv (k, v) VALUES (?, ?)", ("big", long_text))
    con.execute(
        "INSERT INTO items (code, score, note, tag) VALUES (?, ?, ?, ?)",
        ("a1", -3.5, None, "t1"),
    )
    con.execute(
        "INSERT INTO items (code, score, note, tag) VALUES (?, ?, ?, ?)",
        ("b2", 42.25, "hello", "t2"),
    )
    con.commit()
    con.close()

    src = f"""
import sqlite3


def main() -> None:
    conn = sqlite3.connect({str(db_path)!r})
    r_lang = conn.execute("SELECT v FROM kv WHERE k = 'lang'").fetchone()
    r_big = conn.execute("SELECT v FROM kv WHERE k = 'big'").fetchone()
    print("LANG", r_lang.get_str("v") if r_lang is not None else "")
    print("BIG_LEN", len(r_big.get_str("v")) if r_big is not None else -1)

    cnt = conn.execute("SELECT COUNT(*) AS c FROM items").fetchone()
    print("CNT", cnt.get_int("c") if cnt is not None else -1)

    r_neg = conn.execute("SELECT score, note FROM items WHERE code = 'a1'").fetchone()
    if r_neg is not None:
        print("NEG", r_neg.get_float("score"), r_neg.get_str("note", "NULL"))

    conn.execute(
        "INSERT INTO items (code, score, note, tag) VALUES (?, ?, ?, ?)",
        ["c3", "99.75", "От pyfasmc", "t3"],
    )
    conn.execute("UPDATE kv SET v = ? WHERE k = 'lang'", ["Python+FASM"])
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s300_interop", src)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "LANG Русский",
        f"BIG_LEN {len(long_text)}",
        "CNT 2",
        "NEG -3.5 NULL",
    ]

    assert db_path.read_bytes()[:16] == b"SQLite format 3\x00"
    chk = py_sqlite3.connect(str(db_path))
    assert chk.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    assert chk.execute("SELECT v FROM kv WHERE k = 'lang'").fetchone() == ("Python+FASM",)
    assert chk.execute("SELECT v FROM kv WHERE k = 'big'").fetchone() == (long_text,)
    rows = chk.execute("SELECT id, code, score, note, tag FROM items ORDER BY id").fetchall()
    assert rows == [
        (1, "a1", -3.5, None, "t1"),
        (2, "b2", 42.25, "hello", "t2"),
        (3, "c3", 99.75, "От pyfasmc", "t3"),
    ]
    seq = chk.execute("SELECT name, seq FROM sqlite_sequence").fetchall()
    assert seq == [("items", 3)]
    chk.close()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage300_scratch_multipage_overflow_indexes_win64(tmp_path: Path) -> None:
    db_path = tmp_path / "scratch.db"
    src = f"""
import sqlite3


def main() -> None:
    conn = sqlite3.connect({str(db_path)!r})
    conn.executescript(\"\"\"
        CREATE TABLE empty_tbl (
            id INTEGER PRIMARY KEY,
            label TEXT
        );
        CREATE TABLE docs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT UNIQUE NOT NULL,
            body TEXT NOT NULL,
            rank_score REAL DEFAULT 0.0
        );
        CREATE INDEX idx_docs_rank ON docs (rank_score DESC, slug ASC);
        CREATE INDEX idx_docs_dropme ON docs (slug);
    \"\"\")
    pad: str = "x" * 180
    i: int = 0
    while i < 180:
        btxt: str = pad + "_" + str(i)
        if i == 17:
            btxt = ("Блок_" * 900)
        conn.execute(
            "INSERT INTO docs (slug, body, rank_score) VALUES (?, ?, ?)",
            ["doc_" + str(i), btxt, str(float(180 - i))],
        )
        i += 1
    conn.execute("DROP INDEX idx_docs_dropme")
    m_cnt = conn.execute("SELECT COUNT(*) AS c FROM sqlite_master").fetchone()
    print("MASTER_CNT", m_cnt.get_int("c") if m_cnt is not None else -1)
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s300_scratch", src, timeout=60)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    # empty_tbl, docs, sqlite_autoindex_docs_1, sqlite_sequence, idx_docs_rank -> 5 rows
    assert proc.stdout.strip() == "MASTER_CNT 5"

    assert db_path.read_bytes()[:16] == b"SQLite format 3\x00"
    assert db_path.stat().st_size > 4096 * 5  # multi-page + overflow

    chk = py_sqlite3.connect(str(db_path))
    assert chk.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    assert chk.execute("SELECT COUNT(*) FROM empty_tbl").fetchone() == (0,)
    assert chk.execute("SELECT COUNT(*) FROM docs").fetchone() == (180,)
    b17 = chk.execute("SELECT body FROM docs WHERE slug = 'doc_17'").fetchone()
    assert b17 == ("Блок_" * 900,)
    top3 = chk.execute(
        "SELECT slug, rank_score FROM docs ORDER BY rank_score DESC LIMIT 3"
    ).fetchall()
    assert top3 == [("doc_0", 180.0), ("doc_1", 179.0), ("doc_2", 178.0)]
    chk.close()


@pytest.mark.skipif(
    not (HAS_WIN64_FASM and USER_NEXUS_DB.is_file() and USER_SO_DB.is_file()
         and USER_FINFLOW_DB.is_file() and USER_AETHER_DB.is_file()),
    reason="Win64 FASM or user project DBs not available",
)
def test_stage300_real_user_db_copies_readonly_and_mutate(tmp_path: Path) -> None:
    nexus_copy = tmp_path / "nexus_mail.db"
    so_copy = tmp_path / "stackoverflow_data.db"
    finflow_copy = tmp_path / "finflow_accounting.db"
    aether_copy = tmp_path / "aether_cms.db"
    shutil.copy2(USER_NEXUS_DB, nexus_copy)
    shutil.copy2(USER_SO_DB, so_copy)
    so_wal = USER_SO_DB.with_name(USER_SO_DB.name + "-wal")
    if so_wal.is_file():
        shutil.copy2(so_wal, so_copy.with_name(so_copy.name + "-wal"))
    shutil.copy2(USER_FINFLOW_DB, finflow_copy)
    shutil.copy2(USER_AETHER_DB, aether_copy)

    def _cp_counts(db: Path, tables: list[str]) -> dict[str, int]:
        c = py_sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        out = {t: c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tables}
        c.close()
        return out

    nexus_exp = _cp_counts(nexus_copy, ["accounts", "emails", "attachments", "server_logs"])
    so_exp = _cp_counts(
        so_copy,
        ["users", "questions", "tags", "question_tags", "answers", "comments", "votes"],
    )
    ff_exp = _cp_counts(finflow_copy, ["settings", "accounts", "categories", "transactions"])

    src = f"""
import sqlite3


def _cnt(conn: sqlite3.Connection, tbl: str) -> int:
    r = conn.execute("SELECT COUNT(*) AS c FROM " + tbl).fetchone()
    return r.get_int("c") if r is not None else -1


def main() -> None:
    n = sqlite3.connect({str(nexus_copy)!r})
    print("NEXUS", _cnt(n, "accounts"), _cnt(n, "emails"), _cnt(n, "attachments"),
          _cnt(n, "server_logs"))
    n.close()

    s = sqlite3.connect({str(so_copy)!r})
    print("SO", _cnt(s, "users"), _cnt(s, "questions"), _cnt(s, "tags"),
          _cnt(s, "question_tags"), _cnt(s, "answers"), _cnt(s, "comments"), _cnt(s, "votes"))
    s.execute("INSERT OR REPLACE INTO tags (name, description) VALUES (?, ?)",
              ["pyfasm_tag", "ok"])
    s.commit()
    s.close()

    f = sqlite3.connect({str(finflow_copy)!r})
    print("FF_BEFORE", _cnt(f, "settings"), _cnt(f, "accounts"),
          _cnt(f, "categories"), _cnt(f, "transactions"))
    f.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
              ["pyfasm_test", "ok"])
    f.commit()
    f.close()

    a = sqlite3.connect({str(aether_copy)!r})
    print("AETHER_USERS", _cnt(a, "users"))
    a.execute("CREATE TABLE IF NOT EXISTS _pyfasm_check (k TEXT PRIMARY KEY)")
    a.execute("INSERT OR REPLACE INTO _pyfasm_check (k) VALUES (?)", ["upgraded"])
    a.commit()
    a.close()


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s300_real_dbs", src, timeout=60)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == (
        f"NEXUS {nexus_exp['accounts']} {nexus_exp['emails']} "
        f"{nexus_exp['attachments']} {nexus_exp['server_logs']}"
    )
    assert lines[1] == (
        f"SO {so_exp['users']} {so_exp['questions']} {so_exp['tags']} "
        f"{so_exp['question_tags']} {so_exp['answers']} {so_exp['comments']} {so_exp['votes']}"
    )
    assert lines[2] == (
        f"FF_BEFORE {ff_exp['settings']} {ff_exp['accounts']} "
        f"{ff_exp['categories']} {ff_exp['transactions']}"
    )
    assert lines[3].startswith("AETHER_USERS ")

    # Verify mutated stackoverflow_data copy (loaded with WAL overlay) passes integrity_check.
    assert so_copy.read_bytes()[:16] == b"SQLite format 3\x00"
    assert not so_copy.with_name(so_copy.name + "-wal").exists()
    so_chk = py_sqlite3.connect(str(so_copy))
    assert so_chk.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    assert so_chk.execute(
        "SELECT description FROM tags WHERE name = 'pyfasm_tag'"
    ).fetchone() == ("ok",)
    so_chk.close()

    # Verify mutated finflow copy passes CPython integrity_check.
    assert finflow_copy.read_bytes()[:16] == b"SQLite format 3\x00"
    ff_chk = py_sqlite3.connect(str(finflow_copy))
    assert ff_chk.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    assert ff_chk.execute(
        "SELECT value FROM settings WHERE key = 'pyfasm_test'"
    ).fetchone() == ("ok",)
    ff_chk.close()

    # Legacy JSON aether_cms.db upgraded to valid binary SQLite3 on commit!
    assert aether_copy.read_bytes()[:16] == b"SQLite format 3\x00"
    a_chk = py_sqlite3.connect(str(aether_copy))
    assert a_chk.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    a_chk.close()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage300_os_lockfileex_contention_win64(tmp_path: Path) -> None:
    db_path = tmp_path / "lock_test.db"
    holder_src = f"""
import sqlite3
import time


def main() -> None:
    conn = sqlite3.connect({str(db_path)!r}, timeout=2.0)
    conn.execute("CREATE TABLE IF NOT EXISTS t (id INTEGER PRIMARY KEY, v TEXT)")
    conn.commit()
    conn.execute("BEGIN IMMEDIATE")
    print("LOCKED", flush=True)
    time.sleep(0.8)
    conn.execute("INSERT INTO t (v) VALUES (?)", ["from_holder"])
    conn.commit()
    conn.close()


if __name__ == "__main__":
    main()
"""
    contender_src = f"""
import sqlite3


def main() -> None:
    got_locked: bool = False
    try:
        c_short = sqlite3.connect({str(db_path)!r}, timeout=0.15)
        c_short.execute("BEGIN IMMEDIATE")
        c_short.close()
    except Exception:
        got_locked = True
    print("SHORT_BLOCKED", got_locked)

    c_wait = sqlite3.connect({str(db_path)!r}, timeout=3.0)
    c_wait.execute("BEGIN IMMEDIATE")
    c_wait.execute("INSERT INTO t (v) VALUES (?)", ["from_contender"])
    c_wait.commit()
    cnt = c_wait.execute("SELECT COUNT(*) AS c FROM t").fetchone()
    print("FINAL_CNT", cnt.get_int("c") if cnt is not None else -1)
    c_wait.close()

    c_stale = sqlite3.connect({str(db_path)!r}, timeout=3.0)
    c_upd = sqlite3.connect({str(db_path)!r}, timeout=3.0)
    c_upd.execute("INSERT INTO t (v) VALUES (?)", ["from_upd"])
    c_upd.commit()
    c_upd.close()

    c_stale.execute("BEGIN IMMEDIATE")
    stale_cnt = c_stale.execute("SELECT COUNT(*) AS c FROM t").fetchone()
    print("STALE_REFRESH_CNT", stale_cnt.get_int("c") if stale_cnt is not None else -1)
    c_stale.commit()
    c_stale.close()


if __name__ == "__main__":
    main()
"""
    h_py = tmp_path / "holder.py"
    h_exe = tmp_path / "holder.exe"
    h_py.write_text(holder_src, encoding="utf-8")
    build_file(
        h_py, h_exe, target="win64", opt_level=2,
        sdk_path=SDK_DIR, cache_dir=tmp_path / "cache", use_cache=False,
    )
    c_py = tmp_path / "contender.py"
    c_exe = tmp_path / "contender.exe"
    c_py.write_text(contender_src, encoding="utf-8")
    build_file(
        c_py, c_exe, target="win64", opt_level=2,
        sdk_path=SDK_DIR, cache_dir=tmp_path / "cache", use_cache=False,
    )

    holder = subprocess.Popen(
        [str(h_exe)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    try:
        assert holder.stdout is not None
        first_line = holder.stdout.readline().strip()
        assert first_line == "LOCKED", first_line
        t0 = time.monotonic()
        cont = subprocess.run(
            [str(c_exe)], capture_output=True, text=True, encoding="utf-8", timeout=10, check=False
        )
        elapsed = time.monotonic() - t0
        holder.wait(timeout=10)
    finally:
        if holder.poll() is None:
            holder.kill()

    assert holder.returncode == 0
    assert cont.returncode == 0, cont.stderr + cont.stdout
    assert cont.stdout.strip().splitlines() == [
        "SHORT_BLOCKED True",
        "FINAL_CNT 2",
        "STALE_REFRESH_CNT 3",
    ]
    assert elapsed >= 0.4


def test_stage300_linux64_cross_asm() -> None:
    src = """
import sqlite3


def main() -> None:
    conn = sqlite3.connect("/tmp/stage300_test.db")
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, name TEXT)")
    conn.execute("INSERT INTO t (name) VALUES (?)", ["hi"])
    conn.commit()
    conn.close()
"""
    _ir, emit = compile_to_asm(src, target="linux64", opt_level=2)
    asm = emit.asm
    assert "_rt_file_lock:" in asm
    assert "_rt_file_unlock:" in asm
    assert "73" in asm  # sys_flock
