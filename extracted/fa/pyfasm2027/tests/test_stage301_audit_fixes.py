"""Stage 301 regression tests: all 7 bug groups audited in v0.196.0.

Covers:
1. GC safety for `_rt_int_to_str`, `_rt_str_strip`, `_rt_exc_msg_str`, and OOM `MemoryError`.
2. Multi-chunk (> 65,535 B) RFC 1951 DEFLATE bit alignment and CPython `zlib` interop.
3. Embedded NUL (`\\x00`) guards on OS paths, `f.readlines()`, `int()`, and `bool(Any)`.
4. `sqlite3` `UPDATE` / `ON CONFLICT DO UPDATE` constraint validation + `with conn:` rollback.
5. `sqlite3` unary `-`/`+`, multi-row `INSERT`, bound `?` param typing, `ALTER TABLE DEFAULT`,
   and `BLOB` equality/cloning/ordering.
6. Native `sqlite3` exception hierarchy (`Error`, `DatabaseError`, `IntegrityError`,
   `OperationalError`) in both strict and `--compat` modes.
7. `dict.values()` equality semantics (alias equality vs fresh view objects vs keys/items).
"""

from __future__ import annotations

import os
import random
import sqlite3 as py_sqlite3
import subprocess
import zlib as py_zlib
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
def test_stage301_bug1_gc_safety_win64(tmp_path: Path) -> None:
    src = """
import gc

def main() -> None:
    kept: list[str] = []
    i: int = 0
    while i < 120:
        kept.append(str(i * 100000 + 7))
        kept.append(f"{-i - 1}")
        i += 1
    ws: str = "   hello_world_gc_test   "
    stripped: str = ws.strip()
    exc_msg: str = ""
    try:
        raise ValueError("boom_payload_12345")
    except ValueError as e:
        exc_msg = str(e)
    # Churn heap and force GC collections
    j: int = 0
    while j < 200:
        tmp: list[str] = [str(j + 999), "x" * 64]
        if len(tmp) == 0:
            print("IMPOSSIBLE")
        j += 1
    gc.collect()
    gc.collect()
    bad: int = 0
    k: int = 0
    while k < 120:
        expected_pos: str = str(k * 100000 + 7)
        expected_neg: str = f"{-k - 1}"
        if kept[k * 2] != expected_pos or len(kept[k * 2]) != len(expected_pos):
            bad += 1
        if kept[k * 2 + 1] != expected_neg or len(kept[k * 2 + 1]) != len(expected_neg):
            bad += 1
        k += 1
    print("BAD", bad)
    print("STRIP", stripped, len(stripped))
    print("EXC", exc_msg)

main()
"""
    proc = _build_and_run(tmp_path, "bug1_gc", src)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert lines == [
        "BAD 0",
        "STRIP hello_world_gc_test 19",
        "EXC boom_payload_12345",
    ]


def test_stage301_bug1_linux64_gc_and_oom_asm() -> None:
    src = """
import gc

def main() -> None:
    s: str = str(123456)
    t: str = "  ok  ".strip()
    gc.collect()
    print(s, t)

main()
"""
    _ir, res = compile_to_asm(src, filename="b1_lin.py", target="linux64", opt_level=2)
    assert "_rt_int_to_str:" in res.asm
    assert "_rt_err_oom" in res.asm
    # Ensure _rt_int_to_str calls _rt_str_alloc (not _rt_alloc)
    body = " ".join(res.asm.split("_rt_int_to_str:", 1)[1].split("\n_rt_", 1)[0].split())
    assert "call _rt_str_alloc" in body
    assert "call _rt_alloc " not in body
    # Ensure _rt_alloc_core raises MemoryError instead of returning NULL
    core_body = " ".join(res.asm.split("_rt_alloc_core:", 1)[1].split("\n_rt_", 1)[0].split())
    assert "mov rdi, _rt_err_oom" in core_body
    assert "call _rt_write_err_exit" in core_body


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage301_bug2_zlib_multichunk_alignment_win64(tmp_path: Path) -> None:
    rng = random.Random(42)
    payloads: dict[str, bytes] = {
        "rep_65536": (b"ABCDEFGH01234567" * 4096),
        "rep_70000": (b"Hello, zlib multi-chunk alignment!\n" * 2000),
        "rep_90000": (b"0123456789abcdefghijklmnopqrstuvwxyz" * 2500),
        "incomp_70000": rng.randbytes(70000),
        "mixed_140000": (b"A" * 66000) + rng.randbytes(66000) + (b"Z" * 8000),
    }
    for name, raw in payloads.items():
        (tmp_path / f"{name}.bin").write_bytes(raw)

    names_code = ", ".join(f'"{k}"' for k in payloads)
    src = f"""
from pathlib import Path
import zlib

def main() -> None:
    base: str = r"{tmp_path}"
    names: list[str] = [{names_code}]
    for nm in names:
        raw: bytes = Path(base + "\\\\" + nm + ".bin").read_bytes()
        comp: bytes = zlib.compress(raw, 6)
        Path(base + "\\\\" + nm + ".z").write_bytes(comp)
        decomp: bytes = zlib.decompress(comp)
        ok: bool = (decomp == raw)
        print(nm, ok, len(comp), len(decomp))

main()
"""
    proc = _build_and_run(tmp_path, "bug2_zlib", src, timeout=90)
    assert proc.returncode == 0, proc.stderr
    lines = proc.stdout.strip().splitlines()
    assert len(lines) == len(payloads)
    for line in lines:
        nm, ok_s, _clen, dlen = line.split()
        assert ok_s == "True", f"Self-decompress mismatch for {nm}"
        raw = payloads[nm]
        assert int(dlen) == len(raw)
        comp = (tmp_path / f"{nm}.z").read_bytes()
        assert py_zlib.decompress(comp) == raw, f"CPython decompress mismatch for {nm}"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage301_bug3_nul_security_and_runtime_win64(tmp_path: Path) -> None:
    existing = tmp_path / "existing.txt"
    existing.write_bytes(b"first\x00after_nul\nsecond\x00end")
    victim = tmp_path / "victim.txt"
    nul_dir = tmp_path / "nuldir"
    nul_dir.mkdir()

    src = f"""
import os
from typing import Any

def check_valerr(tag: str, fn_id: int) -> None:
    base: str = r"{tmp_path}"
    caught: int = 0
    try:
        if fn_id == 0:
            f = open(base + "\\\\victim.txt\\x00.safe", "w")
            f.write("pwned")
            f.close()
        elif fn_id == 1:
            os.remove(base + "\\\\existing.txt\\x00.x")
        elif fn_id == 2:
            os.mkdir(base + "\\\\bad\\x00dir")
        elif fn_id == 3:
            os.replace(base + "\\\\existing.txt\\x00.x", base + "\\\\dst.txt")
        elif fn_id == 4:
            os.replace(base + "\\\\existing.txt", base + "\\\\dst.txt\\x00.x")
        elif fn_id == 5:
            os.rmdir(base + "\\\\nuldir\\x00.x")
        elif fn_id == 6:
            _xs = os.listdir(base + "\\\\nuldir\\x00.x")
        elif fn_id == 7:
            _sz = os.path.getsize(base + "\\\\existing.txt\\x00.x")
        elif fn_id == 8:
            _ap = os.path.abspath(base + "\\\\existing.txt\\x00.x")
        elif fn_id == 9:
            _iv = int("123\\x00garbage")
        elif fn_id == 10:
            _iv2 = int("123\\x00")
    except ValueError:
        caught = 1
    print(tag, caught)

def main() -> None:
    base: str = r"{tmp_path}"
    print("EXISTS", os.path.exists(base + "\\\\existing.txt\\x00.x"))
    print("ISFILE", os.path.isfile(base + "\\\\existing.txt\\x00.x"))
    print("ISDIR", os.path.isdir(base + "\\\\nuldir\\x00.x"))
    print("REAL_EXISTS", os.path.exists(base + "\\\\existing.txt"))
    for idx in range(11):
        check_valerr("ERR_" + str(idx), idx)
    print("GOOD_INT", int("  -42\\n"))
    f = open(base + "\\\\existing.txt", "r")
    lines: list[str] = f.readlines()
    f.close()
    print("RL_CNT", len(lines), len(lines[0]), len(lines[1]))
    print("RL_0_HAS_NUL", "\\x00" in lines[0], lines[0].endswith("\\n"))
    a: Any = "\\x00abc"
    b: Any = ""
    print("DYN_BOOL", bool(a), bool(b))

main()
"""
    proc = _build_and_run(tmp_path, "bug3_nul", src, compat=True)
    assert proc.returncode == 0, proc.stderr
    assert not victim.exists()
    assert existing.exists()
    assert nul_dir.exists()
    out = dict(line.split(" ", 1) for line in proc.stdout.strip().splitlines())
    assert out["EXISTS"] == "False"
    assert out["ISFILE"] == "False"
    assert out["ISDIR"] == "False"
    assert out["REAL_EXISTS"] == "True"
    for idx in range(11):
        assert out[f"ERR_{idx}"] == "1", f"Expected ValueError for ERR_{idx}"
    assert out["GOOD_INT"] == "-42"
    assert out["RL_CNT"] == "2 16 10"
    assert out["RL_0_HAS_NUL"] == "True True"
    assert out["DYN_BOOL"] == "True False"


def test_stage301_bug3_linux64_nul_guards_asm() -> None:
    src = """
import os
from typing import Any

def main() -> None:
    p: str = "x"
    print(os.path.exists(p), os.path.isfile(p), os.path.isdir(p))
    f = open(p, "r")
    _ls: list[str] = f.readlines()
    f.close()
    print(int("42"))
    a: Any = "\\x00abc"
    print(bool(a))

main()
"""
    _ir, res = compile_to_asm(
        src, filename="b3_lin.py", target="linux64", opt_level=2, compat=True
    )
    for sym in (
        "_rt_str_has_nul:",
        "_rt_check_path_no_nul:",
        "_rt_err_nul_path",
        "_rt_str_to_int:",
        "_rt_file_readlines:",
        "_rt_dyn_truth:",
    ):
        assert sym in res.asm, f"Missing {sym} in Linux64 asm"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage301_bug4_sqlite3_update_constraints_and_with_rollback_win64(tmp_path: Path) -> None:
    db_path = tmp_path / "integrity.db"
    src = f"""
import sqlite3

def main() -> None:
    dbp: str = r"{db_path}"
    conn = sqlite3.connect(dbp)
    conn.execute(
        "CREATE TABLE users "
        "(id INTEGER PRIMARY KEY, email TEXT UNIQUE, a TEXT, b TEXT, UNIQUE (a, b))"
    )
    conn.execute("CREATE TABLE tags (id INTEGER PRIMARY KEY, code TEXT)")
    conn.execute("CREATE UNIQUE INDEX idx_tags_code ON tags (code)")
    conn.execute("CREATE TABLE ledger (id INTEGER PRIMARY KEY, amount INTEGER)")
    conn.execute("INSERT INTO users (id, email, a, b) VALUES (1, 'a@x.com', 'x', '1')")
    conn.execute("INSERT INTO users (id, email, a, b) VALUES (2, 'b@x.com', 'y', '2')")
    conn.execute("INSERT INTO tags (id, code) VALUES (1, 't1')")
    conn.execute("INSERT INTO tags (id, code) VALUES (2, 't2')")
    conn.execute("INSERT INTO ledger (id, amount) VALUES (1, 100)")
    conn.commit()

    u_uniq: int = 0
    try:
        conn.execute("UPDATE users SET email = 'a@x.com' WHERE id = 2")
    except sqlite3.IntegrityError:
        u_uniq = 1

    u_pk: int = 0
    try:
        conn.execute("UPDATE users SET id = 1 WHERE id = 2")
    except sqlite3.IntegrityError:
        u_pk = 1

    u_comp: int = 0
    try:
        conn.execute("UPDATE users SET a = 'x', b = '1' WHERE id = 2")
    except sqlite3.IntegrityError:
        u_comp = 1

    u_idx: int = 0
    try:
        conn.execute("UPDATE tags SET code = 't1' WHERE id = 2")
    except sqlite3.IntegrityError:
        u_idx = 1

    # ON CONFLICT DO UPDATE colliding with another row's UNIQUE column
    oc_err: int = 0
    try:
        conn.execute(
            "INSERT INTO users (id, email, a, b) VALUES (2, 'a@x.com', 'z', '3') "
            "ON CONFLICT (id) DO UPDATE SET email = excluded.email"
        )
    except sqlite3.IntegrityError:
        oc_err = 1

    # Valid non-colliding bulk PK shift must succeed
    conn.execute("UPDATE users SET id = id + 1")
    conn.commit()
    conn.close()

    # with conn: rollback on exception (disk DB)
    caught_tx: int = 0
    try:
        with sqlite3.connect(dbp) as c2:
            c2.execute("UPDATE ledger SET amount = 0 WHERE id = 1")
            raise RuntimeError("abort")
    except RuntimeError:
        caught_tx = 1

    # with conn: commit on normal exit (disk DB)
    with sqlite3.connect(dbp) as c3:
        c3.execute("UPDATE ledger SET amount = 250 WHERE id = 1")
    c4 = sqlite3.connect(dbp)
    r_ok = c4.execute("SELECT amount FROM ledger WHERE id = 1").fetchone()
    c4.close()

    # with conn: rollback on exception (:memory: DB)
    mem = sqlite3.connect(":memory:")
    mem.execute("CREATE TABLE m (k INTEGER PRIMARY KEY, v INTEGER)")
    mem.execute("INSERT INTO m (k, v) VALUES (1, 77)")
    mem.commit()
    mem_caught: int = 0
    try:
        with mem as mc:
            mc.execute("UPDATE m SET v = 0 WHERE k = 1")
            raise RuntimeError("mem_abort")
    except RuntimeError:
        mem_caught = 1
    mr = mem.execute("SELECT v FROM m WHERE k = 1").fetchone()
    mem.close()

    print("U", u_uniq, u_pk, u_comp, u_idx, oc_err)
    print("TX", caught_tx, mem_caught)
    print(
        "VALS",
        r_ok.at(0).as_int() if r_ok is not None else -1,
        mr.at(0).as_int() if mr is not None else -1,
    )

main()
"""
    proc = _build_and_run(tmp_path, "bug4_sqlite", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "U 1 1 1 1 1",
        "TX 1 1",
        "VALS 250 77",
    ]
    con = py_sqlite3.connect(str(db_path))
    assert con.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    assert con.execute("SELECT id, email FROM users ORDER BY id").fetchall() == [
        (2, "a@x.com"),
        (3, "b@x.com"),
    ]
    assert con.execute("SELECT amount FROM ledger WHERE id = 1").fetchone() == (250,)
    con.close()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage301_bug5_sqlite3_sql_params_defaults_and_blob_win64(tmp_path: Path) -> None:
    def_db = tmp_path / "defaults.db"
    con = py_sqlite3.connect(str(def_db))
    con.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
    con.execute("INSERT INTO items (id, name) VALUES (1, 'one')")
    con.execute("ALTER TABLE items ADD COLUMN status TEXT DEFAULT 'active'")
    con.execute("CREATE TABLE blobs (id INTEGER PRIMARY KEY, tag TEXT, data BLOB)")
    con.execute("INSERT INTO blobs (id, tag, data) VALUES (1, 'abcd', ?)", (b"\xab\xcd",))
    con.execute("INSERT INTO blobs (id, tag, data) VALUES (2, 'other', ?)", (b"\x01\x02",))
    con.commit()
    con.close()

    work_db = tmp_path / "work.db"
    src = f"""
import sqlite3

def main() -> None:
    c = sqlite3.connect(r"{work_db}")
    c.execute("CREATE TABLE nums (id INTEGER PRIMARY KEY, a INTEGER, b INTEGER)")
    c.execute("INSERT INTO nums (id, a, b) VALUES (1, -10, +20)")
    c.execute("UPDATE nums SET a = a - 1, b = -5 WHERE id = 1")
    rn = c.execute("SELECT a, b FROM nums WHERE a = -11").fetchone()
    print(
        "NUMS",
        rn.at(0).as_int() if rn is not None else 0,
        rn.at(1).as_int() if rn is not None else 0,
    )

    c.execute("CREATE TABLE codes (code TEXT PRIMARY KEY)")
    cur = c.execute("INSERT INTO codes (code) VALUES ('007'), ('008'), ('009')")
    print("MULTI_RC", cur.rowcount)
    mid_err: int = 0
    try:
        c.execute("INSERT INTO codes (code) VALUES ('010'), ('008'), ('011')")
    except sqlite3.IntegrityError:
        mid_err = 1
    cnt_r = c.execute("SELECT COUNT(*) FROM codes").fetchone()
    print("MID_ERR", mid_err, cnt_r.at(0).as_int() if cnt_r is not None else -1)

    r007 = c.execute("SELECT code FROM codes WHERE code = ?", ["007"]).fetchone()
    r7 = c.execute("SELECT code FROM codes WHERE code = ?", ["7"]).fetchone()
    print("PARAM_STR", r007.at(0).as_str() if r007 is not None else "NONE", r7 is None)
    rlim = c.execute("SELECT code FROM codes ORDER BY code LIMIT ?", ["2"]).fetchall()
    print("LIM", len(rlim))
    c.commit()
    c.close()

    cd = sqlite3.connect(r"{def_db}")
    rd = cd.execute("SELECT name, status FROM items WHERE id = 1").fetchone()
    print(
        "DEFAULT",
        rd.at(0).as_str() if rd is not None else "",
        rd.at(1).as_str() if rd is not None else "NULL",
    )
    rb_bad = cd.execute("SELECT id FROM blobs WHERE data = 'abcd'").fetchall()
    print("BLOB_STR_EQ", len(rb_bad))
    rb_all = cd.execute("SELECT id, data FROM blobs ORDER BY id").fetchall()
    print("BLOB_CNT", len(rb_all), len(rb_all[0].at(1).as_bytes()), len(rb_all[1].at(1).as_bytes()))
    cd.close()

main()
"""
    proc = _build_and_run(tmp_path, "bug5_sql", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "NUMS -11 -5",
        "MULTI_RC 3",
        "MID_ERR 1 3",
        "PARAM_STR 007 True",
        "LIM 2",
        "DEFAULT one active",
        "BLOB_STR_EQ 0",
        "BLOB_CNT 2 2 2",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
@pytest.mark.parametrize("compat", [False, True])
def test_stage301_bug6_sqlite3_exception_hierarchy_win64(tmp_path: Path, compat: bool) -> None:
    src = """
import sqlite3

def main() -> None:
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE t (k INTEGER PRIMARY KEY)")
    c.execute("INSERT INTO t (k) VALUES (1)")

    # IntegrityError must NOT catch ZeroDivisionError
    zd_caught: int = 0
    try:
        try:
            _x: int = 1 // 0
        except sqlite3.IntegrityError:
            zd_caught = 1
    except ZeroDivisionError:
        zd_caught = 2

    # ValueError must NOT catch IntegrityError
    ie_caught_by_val: int = 0
    try:
        try:
            c.execute("INSERT INTO t (k) VALUES (1)")
        except ValueError:
            ie_caught_by_val = 1
    except sqlite3.IntegrityError:
        ie_caught_by_val = 2

    # DatabaseError catches IntegrityError and OperationalError
    de_ie: int = 0
    try:
        c.execute("INSERT INTO t (k) VALUES (1)")
    except sqlite3.DatabaseError:
        de_ie = 1

    op_err: int = 0
    try:
        c.execute("SELECT * FROM missing_tbl")
    except sqlite3.OperationalError:
        op_err = 1

    er_op: int = 0
    try:
        c.execute("SELECT * FROM missing_tbl")
    except sqlite3.Error:
        er_op = 1

    c.close()
    print(zd_caught, ie_caught_by_val, de_ie, op_err, er_op)

main()
"""
    tag = "compat" if compat else "strict"
    proc = _build_and_run(tmp_path, f"bug6_exc_{tag}", src, compat=compat)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "2 2 1 1 1"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage301_bug7_dict_values_equality_win64(tmp_path: Path) -> None:
    src = """
def main() -> None:
    d: dict[str, int] = {"a": 1}
    print("VV", d.values() == d.values())
    print("VV_NE", d.values() != d.values())
    print("VK", d.values() == d.keys())
    print("VI", d.values() == d.items())
    v = d.values()
    v2 = v
    v3 = d.values()
    print("SELF", v == v)
    print("ALIAS", v == v2)
    print("FRESH", v == v3)

main()
"""
    proc = _build_and_run(tmp_path, "bug7_dv", src)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip().splitlines() == [
        "VV False",
        "VV_NE True",
        "VK False",
        "VI False",
        "SELF True",
        "ALIAS True",
        "FRESH False",
    ]
