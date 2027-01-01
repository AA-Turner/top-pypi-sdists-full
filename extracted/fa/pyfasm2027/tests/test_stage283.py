"""Stage 283 tests: compat sqlite3 relational features, contextmanager & closing
lowering, `datetime.date.fromisoformat`, inherited field inference, multi-use
nested callback lifting, user-class callback capture, Tk/ttk widget methods,
dead import-loader pruning, strict-mode preservation, and Linux64 ELF64 build.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file
from pyfasmc.errors import PyFasmcError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()
HAS_LINUX64_FASM = HAS_WIN64_FASM or (SDK_DIR / "bin" / "fasm").is_file()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage283_sqlite3_relational_and_datetime_win64(tmp_path: Path) -> None:
    db_file = (tmp_path / "main.db").as_posix()
    bak_file = (tmp_path / "backup.db").as_posix()
    src = f"""
import contextlib
import datetime
import sqlite3


class Store:
    def __init__(self, path: str):
        self.path = path

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    @contextlib.contextmanager
    def session(self):
        conn = self._conn()
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def setup(self):
        with self.session() as conn:
            conn.executescript(
                '''
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS accounts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    initial_balance REAL NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS budgets (
                    cat TEXT NOT NULL,
                    ym TEXT NOT NULL,
                    limit_val REAL NOT NULL,
                    UNIQUE(cat, ym)
                );
                CREATE TABLE IF NOT EXISTS tx (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account_id INTEGER NOT NULL,
                    kind TEXT NOT NULL,
                    amount REAL NOT NULL,
                    note TEXT NOT NULL
                );
                '''
            )
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                ("theme", "light"),
            )
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                ("theme", "dark"),
            )
            rows = [("Card", 100.5), ("Cash", 50.0)]
            conn.executemany(
                "INSERT INTO accounts (name, initial_balance) VALUES (?, ?)",
                rows,
            )
            conn.execute(
                "INSERT INTO budgets (cat, ym, limit_val) VALUES (?, ?, ?)",
                ("Food", "2026-12", 500.0),
            )
            conn.execute(
                "INSERT INTO tx (account_id, kind, amount, note) VALUES (?, ?, ?, ?)",
                (1, "income", 250.25, "Bonus Salary"),
            )
            conn.execute(
                "INSERT INTO tx (account_id, kind, amount, note) VALUES (?, ?, ?, ?)",
                (1, "expense", 40.75, "Coffee Shop"),
            )

    def run_checks(self):
        with self.session() as conn:
            theme = conn.execute(
                "SELECT value FROM settings WHERE key = ?", ("theme",)
            ).fetchone()[0]
            print("THEME", theme)

            dup_err = 0
            try:
                conn.execute(
                    "INSERT INTO budgets (cat, ym, limit_val) VALUES (?, ?, ?)",
                    ("Food", "2026-12", 999.0),
                )
            except sqlite3.IntegrityError:
                dup_err = 1
            print("DUP_ERR", dup_err)

            bals = [
                dict(r)
                for r in conn.execute(
                    '''
                    SELECT a.name,
                           a.initial_balance + COALESCE((
                               SELECT SUM(t.amount)
                               FROM tx t
                               WHERE t.account_id = a.id AND t.kind = 'income'
                           ), 0) - COALESCE((
                               SELECT SUM(t.amount)
                               FROM tx t
                               WHERE t.account_id = a.id AND t.kind = 'expense'
                           ), 0) AS balance
                    FROM accounts a
                    ORDER BY a.id
                    '''
                ).fetchall()
            ]
            for b in bals:
                print("BAL", b["name"], f"{{float(b['balance']):.2f}}")

            joined = conn.execute(
                "SELECT a.name, COUNT(t.id) AS cnt, COALESCE(SUM(t.amount), 0) AS total "
                "FROM accounts a LEFT JOIN tx t ON t.account_id = a.id "
                "GROUP BY a.id ORDER BY a.id"
            ).fetchall()
            for j in joined:
                jd = dict(j)
                print("JOIN", jd["name"], jd["cnt"], f"{{float(jd['total']):.2f}}")

            hit = conn.execute(
                "SELECT note FROM tx WHERE LOWER(note) LIKE ?", ("%coffee%",)
            ).fetchone()
            print("LIKE", hit[0] if hit is not None else "NONE")

        with contextlib.closing(sqlite3.connect(self.path)) as src_c:
            with contextlib.closing(sqlite3.connect("{bak_file}")) as dst_c:
                src_c.backup(dst_c)
        with contextlib.closing(sqlite3.connect("{bak_file}")) as chk_c:
            cnt = chk_c.execute("SELECT COUNT(*) FROM tx").fetchone()[0]
            print("BACKUP_TX", cnt)


def main() -> int:
    s = Store("{db_file}")
    s.setup()
    s.run_checks()
    d1 = datetime.date.fromisoformat("2024-02-29")
    print("LEAP", d1.year, d1.month, d1.day)
    bad = 0
    try:
        datetime.date.fromisoformat("2023-02-29")
    except ValueError:
        bad = 1
    print("BAD_DATE", bad)
    return 0


main()
"""
    script = tmp_path / "s283_db.py"
    script.write_text(src, encoding="utf-8")
    exe = tmp_path / "s283_db.exe"
    build_file(
        script,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=15, check=False)
    assert proc.returncode == 0, proc.stderr
    out = proc.stdout.strip().splitlines()
    assert "THEME dark" in out
    assert "DUP_ERR 1" in out
    assert "BAL Card 310.00" in out
    assert "BAL Cash 50.00" in out
    assert "JOIN Card 2 291.00" in out
    assert "JOIN Cash 0 0.00" in out
    assert "LIKE Coffee Shop" in out
    assert "BACKUP_TX 2" in out
    assert "LEAP 2024 2 29" in out
    assert "BAD_DATE 1" in out


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage283_gui_compat_and_multiuse_nested_callback_win64(tmp_path: Path) -> None:
    src = """
import tkinter as tk
from tkinter import ttk


def _unused_loader():
    import os as _os
    from pathlib import Path as _Path
    return _Path


class BaseModal(tk.Toplevel):
    def __init__(self, master, theme: dict[str, str]):
        super().__init__(master)
        self.theme = theme


class ChildModal(BaseModal):
    def __init__(self, master, theme: dict[str, str]):
        super().__init__(master, theme)
        self.tags_map = {"a": theme["bg"]}
        self.lbl = tk.Label(self, text="hi")
        self.lbl.configure(wraplength=120)
        self.rb = tk.Radiobutton(self, text="opt", state="normal")
        self.cb = ttk.Combobox(self, values=["x", "y"])
        self.cb.configure(values=["p", "q"])
        self.frm = tk.Frame(self)
        _ = self.frm._inner


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.theme = {"bg": "#ffffff"}
        self.tv = ttk.Treeview(self, columns=("c1",))
        self.tv.insert("", "end", iid="r1", values=("10",), tags=("tag_a",))
        self.tv.insert("", "end", iid="r2", values=("20",), tags=("tag_b",))
        self.tv.move("r2", "", 0)
        self.saved = ""
        self._build_dialog({"id": "k1"})

    def _build_dialog(self, item: dict[str, str]):
        modal = BaseModal(self, self.theme)
        val_var = tk.StringVar(value="42")
        entry = tk.Entry(modal, textvariable=val_var)

        def save_item(_e=None):
            self.saved = item["id"] + ":" + val_var.get()
            modal.destroy()

        entry.bind("<Return>", save_item)
        tk.Button(modal, text="OK", command=save_item)
        tk.Button(modal, text="Cancel", command=modal.destroy)
        _ = self.focus_get().__class__ is tk.Entry

    def open_child(self):
        ChildModal(self, self.theme)


def main() -> int:
    app = App()
    kids = app.tv.get_children("")
    print("KIDS", ",".join(kids))
    print("SET", app.tv.set("r1", "c1"))
    tgs = app.tv.item("r1", "tags")
    print("TAG", tgs[0] if len(tgs) > 0 else "")
    app._dispatch_cb(1, "0")
    print("SAVED", app.saved)
    app.open_child()
    print("OK", 1)
    return 0


main()
"""
    script = tmp_path / "s283_gui.py"
    script.write_text(src, encoding="utf-8")
    exe = tmp_path / "s283_gui.exe"
    build_file(
        script,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=15, check=False)
    assert proc.returncode == 0, proc.stderr
    out = proc.stdout.strip().splitlines()
    assert "KIDS r2,r1" in out
    assert "SET 10" in out
    assert "TAG tag_a" in out
    assert "SAVED k1:42" in out
    assert "OK 1" in out


def test_stage283_strict_mode_rejections(tmp_path: Path) -> None:
    cases = [
        (
            "cm.py",
            "import contextlib\n@contextlib.contextmanager\ndef f():\n    yield 1\n",
        ),
        (
            "jv.py",
            "import json\ndef f() -> float:\n"
            "    v: json.JsonValue = json.loads('1.5')\n"
            "    return v + 1.0\n",
        ),
        (
            "rl.py",
            "def f(p: str) -> str:\n"
            "    with open(p, 'r') as fh:\n"
            "        return fh.readline()\n",
        ),
    ]
    for name, code in cases:
        p = tmp_path / name
        p.write_text(code, encoding="utf-8")
        with pytest.raises(PyFasmcError):
            build_file(
                p,
                tmp_path / f"{p.stem}.exe",
                target="win64",
                opt_level=2,
                sdk_path=SDK_DIR,
                cache_dir=tmp_path / "cache",
                use_cache=False,
                compat=False,
            )


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="FASM not available")
def test_stage283_sqlite3_and_date_linux64_elf(tmp_path: Path) -> None:
    src = """
import datetime
import sqlite3


def main() -> int:
    conn = sqlite3.connect("/tmp/s283_test.db")
    conn.execute("CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v REAL)")
    conn.execute(
        "INSERT INTO kv (k, v) VALUES (?, ?) "
        "ON CONFLICT(k) DO UPDATE SET v = excluded.v",
        ("pi", 3.14),
    )
    conn.commit()
    conn.close()
    d = datetime.date.fromisoformat("2026-12-28")
    print(d.year)
    return 0


main()
"""
    script = tmp_path / "s283_linux.py"
    script.write_text(src, encoding="utf-8")
    out_bin = tmp_path / "s283_linux"
    build_file(
        script,
        out_bin,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    data = out_bin.read_bytes()
    assert data[:4] == b"\x7fELF"
    assert len(data) > 4096
