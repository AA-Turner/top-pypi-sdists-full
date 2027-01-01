"""Stage 302 regression tests covering all 12 verified v0.197.0 audit fixes:
1. Any -> CTkFont | None tuple unboxing (main38 startup crash)
2. tkinter.Canvas vector items & N-vertex create_polygon_pts (no 3-vertex cap)
3. Negative Tkinter pixel font sizes, StringVar.trace_add dispatch, <Configure> binding
4. compat_infer record promotion with explicit self.<attr>: List[Dict[...]] = [] (main26)
5. _sqlite3_bin multi-level B-tree interior splits & sqlite_master fixed_root_pgno=1
6. _rt_float_to_fixed Ryu fallback for |x| >= 2^52 and prec > 18 + SDS headers
7. _rt_dyn_eq structural equality for DYN_LIST / DYN_TUPLE / DYN_DICT
8. UTF-8 codepoint semantics for len, [], [:], [::-1], find, upper, lower, dyn len
9. Integer bitshifts (<< / >> >= 64, negative shift ValueError) & _rt_str_to_int overflow
10. re.findall capturing groups & codepoint Match.span()/sub()/split()
11. sys.stdin.read / readline SDS NUL preservation & _rt_free GC_FLAG_DICT pTable free
12. json.py RFC 8259 strict strings/numbers & NaN/Infinity serialization
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
from pathlib import Path
from typing import Any

import pytest

from pyfasmc.backend.emitter import AsmEmitter
from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.runtime.gc_x64 import emit_rt_gc_allocators
from pyfasmc.runtime.linux64_runtime import (
    LINUX64_RUNTIME_REGISTRY,
    emit_linux64_runtime_tree_shaken,
)

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()
HAS_LINUX64_FASM = HAS_WIN64_FASM or (SDK_DIR / "bin" / "fasm").is_file()


def _build_win64(
    tmp_path: Path, name: str, src: str, *, compat: bool = False, opt_level: int = 2
) -> Path:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=opt_level,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage302_bug1_any_ctkfont_tuple_and_gui_hooks(tmp_path: Path) -> None:
    """Bugs #1, #2, #3: Any -> CTkFont|None, Canvas N-vertex poly, neg font, trace_add."""
    src = r'''
import tkinter as tk
from typing import Any

class DemoApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.trace_hits: int = 0
        self.cfg_hits: int = 0
        self.var = tk.StringVar("init")
        self.var.trace_add("write", lambda *_a: self._on_trace())
        self.var.set("changed")
        self.var.set("again")

    def _on_trace(self) -> None:
        self.trace_hits += 1

def make_label(parent: Any, font: Any = None) -> tk.Label:
    return tk.Label(parent, text="Hi", font=font or ("Segoe UI", -13, "bold"))

def make_label_2(parent: Any, font: Any = None) -> tk.Label:
    return tk.Label(parent, text="Hi2", font=font or ("Arial", -11))

def main() -> int:
    root = tk.Tk()
    # Bug #1: Any holding 3-tuple, 2-tuple, None, CTkFont
    l1 = make_label(root)
    l2 = make_label_2(root)
    l3 = make_label(root, font=("Consolas", 14, "normal"))
    l4 = tk.Label(root, text="ok", font=None)
    print("L1", l1.font.family, l1.font.size, l1.font.weight)
    print("L2", l2.font.family, l2.font.size, l2.font.weight)
    print("L3", l3.font.family, l3.font.size, l3.font.weight)
    print("L4_OK", l4.text)

    # Bug #2: Canvas vector ops + 8-vertex polygon preserved
    c = tk.Canvas(root, width=200, height=150, bg="#112233")
    id_l = c.create_line(0.0, 0.0, 100.0, 100.0, fill="#FF0000", width=2.0)
    id_r = c.create_rectangle(10.0, 10.0, 80.0, 60.0, fill="#00FF00", outline="#FFFFFF", width=2.0)
    id_o = c.create_oval(20.0, 20.0, 90.0, 90.0, fill="#0000FF", outline="#FFFF00", width=1.0)
    id_a = c.create_arc(10.0, 10.0, 60.0, 60.0, start=0.0, extent=120.0, fill="#AA00AA")
    pts: list[float] = [
        10.0, 10.0, 20.0, 5.0, 30.0, 10.0, 35.0, 20.0,
        30.0, 30.0, 20.0, 35.0, 10.0, 30.0, 5.0, 20.0,
    ]
    id_p = c.create_polygon_pts(pts, fill="#00AAAA", outline="#FFFFFF", width=1.0)
    id_t = c.create_text(50.0, 50.0, text="Vec", fill="#FFFFFF", anchor="center")
    print("CV_CNT", len(c.cv_kinds), len(c.cv_coords[4]))
    c.itemconfig(id_t, text="Updated", fill="#123456")
    print("CV_UPD", c.cv_texts[5], c.cv_fills[5])
    c.delete(str(id_l))
    print("CV_DEL1", len(c.cv_kinds))
    c.delete("all")
    print("CV_DELALL", len(c.cv_kinds), len(c.items))

    # Bug #3: trace_add & negative font height
    app = DemoApp()
    print("TRACE", app.trace_hits, app.var.get())
    f_neg = l1.font.to_font()
    print("NEG_OK", f_neg.get_height() >= 0)
    assert id_r > 0 and id_o > 0 and id_a > 0 and id_p > 0
    return 0

main()
'''
    exe = _build_win64(tmp_path, "s302_b123", src, compat=True)
    p = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert p.returncode == 0, p.stdout + p.stderr
    assert p.stdout.strip().splitlines() == [
        "L1 Segoe UI -13 bold",
        "L2 Arial -11 normal",
        "L3 Consolas 14 normal",
        "L4_OK ok",
        "CV_CNT 6 16",
        "CV_UPD Updated #123456",
        "CV_DEL1 5",
        "CV_DELALL 0 0",
        "TRACE 2 again",
        "NEG_OK True",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage302_bug4_compat_infer_particles_record_promotion(tmp_path: Path) -> None:
    """Bug #4: Explicit self.particles: List[Dict[str, float]] = [] + alive = [] reassignment."""
    src = r'''
from typing import Dict, List

class ParticleBox:
    def __init__(self) -> None:
        self.particles: List[Dict[str, float]] = []

    def spawn(self) -> None:
        for i in range(5):
            self.particles.append({
                "x": float(i),
                "y": float(i) * 2.0,
                "vx": 1.0,
                "vy": -0.5,
                "color": "#FFFFFF",
                "life": i + 1,
            })

    def step(self) -> None:
        alive = []
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["life"] -= 1
            if p["life"] > 0:
                alive.append(p)
        self.particles = alive

    def first_x_life(self) -> tuple[int, int]:
        return (int(self.particles[0]["x"]), int(self.particles[0]["life"]))

def main() -> int:
    b = ParticleBox()
    b.spawn()
    print("INIT", len(b.particles))
    b.step()
    b.step()
    fx, fl = b.first_x_life()
    print("AFTER2", len(b.particles), fx, fl)
    return 0

main()
'''
    exe = _build_win64(tmp_path, "s302_b4", src, compat=True)
    p = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert p.returncode == 0, p.stdout + p.stderr
    assert p.stdout.strip().splitlines() == [
        "INIT 5",
        "AFTER2 3 4 1",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage302_bug5_sqlite3_multilevel_btree_integrity(tmp_path: Path) -> None:
    """Bug #5: Multi-level table (528 rows), index (120 rows), and sqlite_master (450 tables)."""
    db_tbl = tmp_path / "tbl.db"
    db_idx = tmp_path / "idx.db"
    db_mst = tmp_path / "mst.db"
    src = f'''
import sqlite3

def main() -> int:
    # 1. 528-row large-payload table (triggers ci == len(icells) - 1 interior split)
    conn = sqlite3.connect(r"{db_tbl}")
    conn.execute("CREATE TABLE big (id INTEGER PRIMARY KEY, payload TEXT)")
    pad: str = "X" * 1800
    i: int = 0
    while i < 528:
        conn.execute("INSERT INTO big (id, payload) VALUES (?, ?)", [str(i + 1), pad + str(i)])
        i += 1
    conn.commit()
    conn.close()

    # 2. 120-row indexed large-key table (triggers index B-tree multi-level split)
    conn2 = sqlite3.connect(r"{db_idx}")
    conn2.execute("CREATE TABLE idx_t (id INTEGER PRIMARY KEY, k TEXT)")
    conn2.execute("CREATE INDEX idx_k ON idx_t (k)")
    kpad: str = "K" * 350
    j: int = 0
    while j < 120:
        conn2.execute("INSERT INTO idx_t (id, k) VALUES (?, ?)", [str(j + 1), kpad + str(1000 + j)])
        j += 1
    conn2.commit()
    conn2.close()

    # 3. 450 tables (triggers sqlite_master fixed_root_pgno=1 multi-level split)
    conn3 = sqlite3.connect(r"{db_mst}")
    t: int = 0
    while t < 450:
        conn3.execute("CREATE TABLE tbl_" + str(t) + " (id INTEGER PRIMARY KEY, v TEXT)")
        t += 1
    conn3.commit()
    conn3.close()
    print("OK")
    return 0

main()
'''
    exe = _build_win64(tmp_path, "s302_b5", src, compat=False)
    p = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert p.returncode == 0, p.stdout + p.stderr
    assert p.stdout.strip() == "OK"

    for db_p, query, expected in [
        (db_tbl, "SELECT COUNT(*) FROM big", [(528,)]),
        (db_idx, "SELECT COUNT(*) FROM idx_t", [(120,)]),
        (
            db_mst,
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name LIKE 'tbl_%'",
            [(450,)],
        ),
    ]:
        con = sqlite3.connect(str(db_p))
        try:
            assert con.execute("PRAGMA integrity_check").fetchall() == [("ok",)], db_p.name
            assert con.execute(query).fetchall() == expected, db_p.name
        finally:
            con.close()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage302_bug6_float_to_fixed_and_bug7_dyn_eq(tmp_path: Path) -> None:
    """Bug #6: float fixed formatting >= 2^52 & prec > 18. Bug #7: dyn_eq containers."""
    src = r'''
from typing import Any

def eq_any(a: Any, b: Any) -> bool:
    return bool(a == b)

def main() -> int:
    print("F1", f"{1e20:.2f}")
    print("F2", f"{-1e20:.2f}")
    print("F3", f"{0.5:.25f}")
    print("F4", f"{1.5e-20:.22f}")
    print("F5", f"{-0.0:.2f}")
    print("F6", f"{123.456:.2f}")
    s_big: str = f"{1e308:.2f}"
    print("F7", len(s_big), s_big[0], s_big[-3:])

    # Bug #7: structural equality on Any holding list/tuple/dict
    l1: Any = [1, 2, [3, 4]]
    l2: Any = [1, 2, [3, 4]]
    l3: Any = [1, 2, [3, 5]]
    t1: Any = (10, "hi")
    t2: Any = (10, "hi")
    t3: Any = (10, "bye")
    d1: Any = {"a": [1, 2], "b": 3}
    d2: Any = {"b": 3, "a": [1, 2]}
    d3: Any = {"a": [1, 9], "b": 3}
    print("EQ_L", eq_any(l1, l2), eq_any(l1, l3))
    print("EQ_T", eq_any(t1, t2), eq_any(t1, t3))
    print("EQ_D", eq_any(d1, d2), eq_any(d1, d3))
    print("EQ_M", eq_any(l1, t1), eq_any(d1, l1))
    return 0

main()
'''
    exe = _build_win64(tmp_path, "s302_b67", src, compat=True)
    p = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert p.returncode == 0, p.stdout + p.stderr
    lines = p.stdout.strip().splitlines()
    assert lines == [
        f"F1 {1e20:.2f}",
        f"F2 {-1e20:.2f}",
        f"F3 {0.5:.25f}",
        f"F4 {1.5e-20:.22f}",
        f"F5 {-0.0:.2f}",
        f"F6 {123.456:.2f}",
        f"F7 {309 + 3} 1 .00",
        "EQ_L True False",
        "EQ_T True False",
        "EQ_D True False",
        "EQ_M False False",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage302_bug8_utf8_codepoints_and_bug10_re(tmp_path: Path) -> None:
    """Bug #8: UTF-8 codepoint string ops. Bug #10: re.findall groups & codepoint spans."""
    src = r'''
import re
from typing import Any

def dyn_len(x: Any) -> int:
    return len(x)

def main() -> int:
    s1: str = "Привет"
    s2: str = "Привет мир"
    s3: str = "a😀b"
    s4: str = "a\x00b"
    s5: str = "Ёжик café"
    print("LEN", len(s1), len(s2), len(s3), len(s4), len(s5), dyn_len(s1), dyn_len(s3))
    print("IDX", s1[0], s1[-1], s3[1], s3[2], ord(s1[0]))
    print("SL1", s2[0:6], s2[7:10], s3[1:2])
    print("REV", s1[::-1], s3[::-1], s4[::-1])
    print("STP", s1[::2])
    print("FND", s2.find("мир"), s3.find("b"), s4.find("b"))
    print("REP", s2.replace("мир", "друг"))
    parts: list[str] = s2.split(" ")
    print("SPL", len(parts), parts[0], parts[1])
    print("UPR", s1.upper(), s5.upper())
    print("LWR", s1.upper().lower(), s5.upper().lower())

    # Bug #10: re capturing groups & codepoint spans
    fa: list[str] = re.findall(r"(\w+)=\d+", "a=1 b=2")
    print("FA", len(fa), fa[0], fa[1])
    m: re.Match = re.search("мир", s2)
    print("SPAN", m.start(0), m.end(0), m.group(0))
    print("SUB", re.sub("мир", "друг", s2))
    sp: list[str] = re.split(r"\s+", s2)
    print("RSPL", len(sp), sp[0], sp[1])
    return 0

main()
'''
    exe = _build_win64(tmp_path, "s302_b810", src, compat=True)
    p = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert p.returncode == 0, p.stdout + p.stderr
    s1, s2, s3, s4, s5 = "Привет", "Привет мир", "a😀b", "a\x00b", "Ёжик café"
    assert p.stdout.strip().splitlines() == [
        f"LEN {len(s1)} {len(s2)} {len(s3)} {len(s4)} {len(s5)} {len(s1)} {len(s3)}",
        f"IDX {s1[0]} {s1[-1]} {s3[1]} {s3[2]} {ord(s1[0])}",
        f"SL1 {s2[0:6]} {s2[7:10]} {s3[1:2]}",
        f"REV {s1[::-1]} {s3[::-1]} {s4[::-1]}",
        f"STP {s1[::2]}",
        f"FND {s2.find('мир')} {s3.find('b')} {s4.find('b')}",
        f"REP {s2.replace('мир', 'друг')}",
        "SPL 2 Привет мир",
        f"UPR {s1.upper()} {s5.upper()}",
        f"LWR {s1.upper().lower()} {s5.upper().lower()}",
        "FA 2 a b",
        "SPAN 7 10 мир",
        "SUB Привет друг",
        "RSPL 2 Привет мир",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage302_bug9_shifts_and_str_to_int_overflow(tmp_path: Path) -> None:
    """Bug #9: bitshift >= 64, negative shift ValueError, int() overflow."""
    src = r'''
def main() -> int:
    k: int = 64
    neg: int = -1
    print("SH", 1 << k, 1 >> k, (-1) >> k)
    print("MINMAX", int("9223372036854775807"), int("-9223372036854775808"))
    for tag, mode in [("LNEG", 1), ("RNEG", 2), ("OVF1", 3), ("OVF2", 4), ("VAL", 5)]:
        caught: str = "none"
        try:
            if mode == 1:
                _ = 1 << neg
            elif mode == 2:
                _ = 1 >> neg
            elif mode == 3:
                _ = int("9223372036854775808")
            elif mode == 4:
                _ = int("99999999999999999999")
            else:
                _ = int("99999999999999999999x")
        except OverflowError:
            caught = "OverflowError"
        except ValueError:
            caught = "ValueError"
        print(tag, caught)
    return 0

main()
'''
    exe = _build_win64(tmp_path, "s302_b9", src, compat=False)
    p = subprocess.run([str(exe)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert p.returncode == 0, p.stdout + p.stderr
    assert p.stdout.strip().splitlines() == [
        "SH 0 0 -1",
        "MINMAX 9223372036854775807 -9223372036854775808",
        "LNEG ValueError",
        "RNEG ValueError",
        "OVF1 OverflowError",
        "OVF2 OverflowError",
        "VAL ValueError",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage302_bug11_stdin_nul_and_bug12_json_strict(tmp_path: Path) -> None:
    """Bug #11: stdin SDS NUL safety. Bug #12: json RFC 8259 strictness & NaN/Inf."""
    src_stdin = r'''
import sys

def main() -> int:
    l1: str = sys.stdin.readline()
    rest: str = sys.stdin.read()
    print("L1", len(l1), ord(l1[2]))
    print("RST", len(rest), ord(rest[2]))
    return 0

main()
'''
    exe_in = _build_win64(tmp_path, "s302_b11", src_stdin, compat=False)
    p_in = subprocess.run(
        [str(exe_in)],
        input=b"ab\x00cd\nef\x00gh",
        capture_output=True,
        timeout=30,
    )
    assert p_in.returncode == 0, p_in.stdout + p_in.stderr
    assert p_in.stdout.decode("utf-8").strip().splitlines() == [
        "L1 6 0",
        "RST 5 0",
    ]

    src_json = r'''
import json

def main() -> int:
    bad: list[str] = ["01", "1.", ".5", "1e", "1e+", "+1", "\"a\nb\"", "\"a\x00b\""]
    bad_cnt: int = 0
    for s in bad:
        try:
            _ = json.loads(s)
        except Exception:
            bad_cnt += 1
    print("BAD", bad_cnt, len(bad))
    print(
        "SPEC",
        json.dumps_float(float("nan")),
        json.dumps_float(float("inf")),
        json.dumps_float(float("-inf")),
    )
    d: dict[str, float] = {"a": float("nan"), "b": float("inf"), "c": float("-inf")}
    print("DSPEC", json.dumps_dict_str_float(d))
    return 0

main()
'''
    exe_j = _build_win64(tmp_path, "s302_b12", src_json, compat=False)
    p_j = subprocess.run([str(exe_j)], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert p_j.returncode == 0, p_j.stdout + p_j.stderr
    assert p_j.stdout.strip().splitlines() == [
        "BAD 8 8",
        "SPEC NaN Infinity -Infinity",
        'DSPEC {"a": NaN, "b": Infinity, "c": -Infinity}',
    ]


def test_stage302_bug11_gc_free_dict_ptable_asm() -> None:
    """Verify _rt_free checks GC_FLAG_DICT (2) and calls _rt_vm_free on both targets."""
    for target in ("win64", "linux64"):
        em = AsmEmitter()
        emit_rt_gc_allocators(em, target=target)
        asm = em.render().asm
        idx = asm.index("_rt_free:")
        body = asm[idx : asm.index("_rt_realloc:", idx)]
        norm = " ".join(body.split())
        assert "cmp qword [r12 + 24], 2" in norm, f"{target} _rt_free missing GC_FLAG_DICT check"
        assert "call _rt_vm_free" in norm, f"{target} _rt_free missing _rt_vm_free call"


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="FASM not available")
def test_stage302_linux64_all_helpers_assemble(tmp_path: Path) -> None:
    """Cross-assemble ALL modified Stage 302 Linux64 runtime units + bitshifts via FASM."""
    src = r'''
import sys
from typing import Any

def check_all() -> int:
    s: str = "Привет мир"
    a: int = len(s)
    b: str = s[0]
    c: str = s[::-1]
    d: int = s.find("мир")
    e: str = s.upper().lower()
    f: str = f"{1e20:.2f}"
    g: int = int("12345")
    h: int = 1 << 64
    i: int = (-1) >> 64
    x: Any = [1, 2]
    y: Any = [1, 2]
    eq: bool = bool(x == y)
    dl: int = len(x)
    rl: str = sys.stdin.readline()
    rd: str = sys.stdin.read()
    tot: int = a + d + g + h + i + dl + len(b) + len(c) + len(e) + len(f)
    return tot + len(rl) + len(rd) + (1 if eq else 0)

print(check_all())
'''
    py_path = tmp_path / "l64_s302.py"
    py_path.write_text(src, encoding="utf-8")
    _, emitted = compile_to_asm(src, target="linux64", opt_level=2, compat=True)
    asm_path = tmp_path / "l64_s302.asm"
    out_path = tmp_path / "l64_s302.elf"
    asm_path.write_text(emitted.asm, encoding="utf-8")
    fasm = SDK_DIR / "bin" / ("fasm.exe" if os.name == "nt" else "fasm")
    p = subprocess.run(
        [str(fasm), str(asm_path), str(out_path)], capture_output=True, text=True, timeout=30
    )
    assert p.returncode == 0, p.stdout + p.stderr
    assert out_path.is_file() and out_path.stat().st_size > 0
    # Sanity: ensure LINUX_UNITS has all new entries
    for sym in (
        "_rt_str_len_cp",
        "_rt_float_to_fixed",
        "_rt_dyn_eq",
        "_rt_str_index",
        "_rt_str_slice",
        "_rt_str_find",
        "_rt_str_upper",
        "_rt_str_lower",
        "_rt_str_to_int",
        "_rt_sys_stdin_read",
        "_rt_sys_stdin_readline",
    ):
        assert sym in LINUX64_RUNTIME_REGISTRY
    _unused: Any = emit_linux64_runtime_tree_shaken
