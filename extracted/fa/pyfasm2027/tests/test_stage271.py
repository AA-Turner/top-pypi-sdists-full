"""Stage 271 tests: pure-FASM JSON-backed `sqlite3` SQL subset (Win64 strict E2E
including disk persistence, PK/UNIQUE conflicts, OR IGNORE/REPLACE, aggregates,
ORDER BY DESC LIMIT, UPDATE/DELETE, rollback) + Linux64 ELF64 cross-compile.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = False,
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
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage271_sqlite3_crud_persist_strict_win64(tmp_path: Path) -> None:
    db_path = tmp_path / "cms.json_db"
    src = f"""
import sqlite3


def main() -> None:
    conn = sqlite3.connect({str(db_path)!r}, timeout=15.0)
    conn.executescript(\"\"\"
        PRAGMA foreign_keys = ON;
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS pages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT UNIQUE NOT NULL,
            views_count INTEGER DEFAULT 0,
            status TEXT DEFAULT 'draft'
        );
    \"\"\")
    conn.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", ["site", "Aether"])
    conn.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", ["site", "Other"])
    conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('theme', ?)", ["dark"])

    c1 = conn.execute(
        "INSERT INTO pages (slug, views_count, status) VALUES (?, ?, ?)",
        ["home", "10", "published"],
    )
    c2 = conn.execute(
        "INSERT INTO pages (slug, views_count, status) VALUES (?, ?, ?)",
        ["about", "25", "published"],
    )
    c3 = conn.execute(
        "INSERT INTO pages (slug, views_count, status) VALUES (?, ?, ?)",
        ["draft1", "5", "draft"],
    )
    print(c1.lastrowid, c2.lastrowid, c3.lastrowid)

    dup_err: bool = False
    try:
        conn.execute(
            "INSERT INTO pages (slug, views_count) VALUES (?, ?)",
            ["home", "99"],
        )
    except Exception:
        dup_err = True
    print(dup_err)

    cnt = conn.execute("SELECT COUNT(*) AS c FROM pages WHERE status = 'published'").fetchone()
    tot = conn.execute("SELECT COALESCE(SUM(views_count), 0) AS s FROM pages").fetchone()
    print(cnt.get_int("c") if cnt is not None else -1, tot.get_int("s") if tot is not None else -1)

    top = conn.execute(
        "SELECT id, slug, views_count FROM pages ORDER BY views_count DESC LIMIT 2"
    ).fetchall()
    print(len(top), top[0].get_str("slug"), top[1].get_str("slug"))

    conn.execute("UPDATE pages SET views_count = ? WHERE slug = ?", ["40", "home"])
    conn.execute("DELETE FROM pages WHERE slug = ?", ["draft1"])
    conn.commit()
    conn.close()

    # Reopen from disk to verify persistence and rollback semantics.
    c2_conn = sqlite3.connect({str(db_path)!r})
    c2_conn.execute("DELETE FROM pages WHERE slug = ?", ["about"])
    c2_conn.rollback()
    rem = c2_conn.execute("SELECT COUNT(*) AS c FROM pages").fetchone()
    st = c2_conn.execute("SELECT value FROM settings WHERE key = 'site'").fetchone()
    hm = c2_conn.execute("SELECT views_count FROM pages WHERE slug = 'home'").fetchone()
    print(
        rem.get_int("c") if rem is not None else -1,
        st.get_str("value") if st is not None else "",
        hm.get_int("views_count") if hm is not None else -1,
    )


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s271_sqlite3", src, compat=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "1 2 3",
        "True",
        "2 40",
        "2 about home",
        "2 Aether 40",
    ]


def test_stage271_sqlite3_linux64_cross_compile() -> None:
    src = """
import sqlite3


def main() -> None:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT)")
    c = conn.execute("INSERT INTO t (name) VALUES (?)", ["hi"])
    r = conn.execute("SELECT name FROM t WHERE id = ?", ["1"]).fetchone()
    print(c.lastrowid, r.get_str("name") if r is not None else "")
"""
    _ir, res = compile_to_asm(src, target="linux64", sdk_path=SDK_DIR, compat=False)
    assert "format ELF64" in res.asm
    assert "mod_sqlite3__connect" in res.asm
