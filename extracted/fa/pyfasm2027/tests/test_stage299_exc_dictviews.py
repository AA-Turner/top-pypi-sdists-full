"""Stage 299 tests: Bug #4 (structured ExcBox exception objects) and
Bug #8 (zero-allocation live dict_keys/dict_values/dict_items views with set ops).
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()
HAS_LINUX64_FASM = HAS_WIN64_FASM or (SDK_DIR / "bin" / "fasm").is_file()


def _build_win64(tmp_path: Path, name: str, src: str, *, compat: bool = False) -> Path:
    py_path = tmp_path / f"{name}.py"
    exe_path = tmp_path / f"{name}.exe"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        exe_path,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    return res.assemble_result.output_path


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_bug4_excbox_fields_isinstance_and_gc_win64(tmp_path: Path) -> None:
    missing = (tmp_path / "no_such_file_299.txt").as_posix()
    src = f"""
import gc
import json
from typing import Optional


def main() -> int:
    # 1. Real FileNotFoundError from open() populates errno, strerror, filename, args
    try:
        open("{missing}", "r")
    except OSError as e:
        opt_fn: Optional[str] = e.filename
        fn: str = opt_fn if opt_fn is not None else "<none>"
        print("OPEN", e.errno, fn == "{missing}", len(e.args), len(e.strerror) > 0)
        print("OPEN_IS", isinstance(e, OSError), isinstance(e, FileNotFoundError),
              isinstance(e, ValueError), isinstance(e, (KeyError, FileNotFoundError)))

    # 2. Explicit OSError(msg) -> errno=0, filename=None
    try:
        raise OSError("disk full")
    except OSError as e2:
        print("OS1", e2.errno, e2.filename is None, e2.strerror, str(e2), e2.args)

    # 3. Explicit OSError(errno, strerror, filename)
    try:
        raise PermissionError(13, "Permission denied", "/etc/shadow")
    except OSError as e3:
        opt_fn3: Optional[str] = e3.filename
        fn3: str = opt_fn3 if opt_fn3 is not None else "<none>"
        print("OS3", e3.errno, e3.strerror, fn3, str(e3), e3.args)
        print("OS3_IS", isinstance(e3, PermissionError), isinstance(e3, OSError))

    # 4. SystemExit code (int, empty, str) + BaseException vs Exception
    try:
        raise SystemExit(42)
    except SystemExit as se1:
        print("SE1", se1.code, isinstance(se1, SystemExit),
              isinstance(se1, Exception), isinstance(se1, BaseException))
    try:
        raise SystemExit()
    except SystemExit as se2:
        print("SE2", se2.code, len(se2.args))
    try:
        raise SystemExit("fatal-msg")
    except SystemExit as se3:
        print("SE3", se3.code, str(se3))

    # 5. json.JSONDecodeError -> pos, lineno, colno, doc, msg
    bad_json: str = '{{"a": 1,\\n "b": @}}'
    try:
        json.loads(bad_json)
    except json.JSONDecodeError as je:
        print("JSON", je.lineno, je.colno, je.pos, je.msg, je.doc == bad_json)
        print("JSON_IS", isinstance(je, json.JSONDecodeError), isinstance(je, ValueError))

    # 6. ImportError / ModuleNotFoundError name= keyword
    try:
        raise ModuleNotFoundError("No module named 'foo'", name="foo")
    except ImportError as ie:
        print("IMP", ie.name, str(ie), isinstance(ie, ModuleNotFoundError),
              isinstance(ie, ImportError))

    # 7. Preserve ExcBox across Optional[Exception], raise or, reraise, and gc.collect()
    saved: Optional[Exception] = None
    try:
        raise PermissionError(13, "secret", "/tmp/k")
    except PermissionError as pe:
        saved = pe
    gc.collect()
    try:
        try:
            raise saved or ValueError("fallback")
        except Exception as re_e:
            print("RE1", isinstance(re_e, PermissionError), re_e.errno)
            raise
    except OSError as re_os:
        print("RE2", isinstance(re_os, PermissionError), re_os.errno, re_os.strerror)

    # 8. First-class constructor value
    v_obj: ValueError = ValueError("boom")
    print("CTOR", str(v_obj), v_obj.args, isinstance(v_obj, ValueError))
    return 0


main()
"""
    exe = _build_win64(tmp_path, "s299_exc", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "OPEN 2 True 2 True",
        "OPEN_IS True True False True",
        "OS1 0 True disk full disk full ['disk full']",
        "OS3 13 Permission denied /etc/shadow [Errno 13] Permission denied: '/etc/shadow' "
        "['13', 'Permission denied']",
        "OS3_IS True True",
        "SE1 42 True False True",
        "SE2 0 0",
        "SE3 1 fatal-msg",
        "JSON 2 7 15 Invalid JSON value True",
        "JSON_IS True True",
        "IMP foo No module named 'foo' True True",
        "RE1 True 13",
        "RE2 True 13 secret",
        "CTOR boom ['boom'] True",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_bug8_live_dict_views_and_set_ops_win64(tmp_path: Path) -> None:
    src = """
def main() -> int:
    d1: dict[str, int] = {"a": 1, "b": 2, "c": 3}
    d2: dict[str, int] = {"b": 2, "c": 99, "d": 4}
    k1 = d1.keys()
    v1 = d1.values()
    i1 = d1.items()
    k2 = d2.keys()
    i2 = d2.items()

    print("INIT", len(k1), len(v1), len(i1), "a" in k1, 2 in v1, ("b", 2) in i1, ("b", 9) in i1)
    print("PRINT", k1, v1, i1)
    print("STR", str(k1))

    # Set operations on keys and items
    print("K_AND", sorted(k1 & k2))
    print("K_OR", sorted(k1 | k2))
    print("K_SUB", sorted(k1 - k2))
    print("K_XOR", sorted(k1 ^ k2))
    print("K_SET", sorted(k1 & {"a", "z"}))
    print("I_AND", sorted(i1 & i2))
    print("I_SUB", sorted(i1 - i2))
    print("DISJ", k1.isdisjoint({"x", "y"}), k1.isdisjoint(k2), i1.isdisjoint(i2))

    # Live mutation reflection
    d1["z"] = 10
    d1.pop("a")
    print("LIVE", len(k1), len(v1), len(i1), "a" in k1, "z" in k1, 10 in v1, ("z", 10) in i1)
    print("LIVE_LIST", list(k1), list(v1), list(i1))

    # Equality and subset comparisons
    d3: dict[str, int] = {"b": 2, "c": 3, "z": 10}
    print("EQ", k1 == d3.keys(), i1 == d3.items(), k1 == {"b", "c", "z"}, k1 != k2)
    print("SUB", {"b", "z"} < k1, {"b", "c", "z"} <= k1, k1 > {"b"})

    # Boxed keys (tuple)
    dt1: dict[tuple[int, int], int] = {(1, 2): 10, (3, 4): 20}
    dt2: dict[tuple[int, int], int] = {(3, 4): 20, (5, 6): 30}
    print("TUP_OPS", sorted(dt1.keys() & dt2.keys()), sorted(dt1.items() & dt2.items()))

    # Clear reflects immediately
    d1.clear()
    print("CLR", len(k1), bool(k1), bool(v1), bool(i1))

    # Unhashable item values equality
    ul1: dict[str, list[int]] = {"x": [1, 2], "y": [3]}
    ul2: dict[str, list[int]] = {"y": [3], "x": [1, 2]}
    print("UL_EQ", ul1.items() == ul2.items(), ul1.items() != ul2.items())
    return 0


main()
"""
    exe = _build_win64(tmp_path, "s299_dviews", src, compat=False)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "INIT 3 3 3 True True True False",
        "PRINT dict_keys(['a', 'b', 'c']) dict_values([1, 2, 3]) "
        "dict_items([('a', 1), ('b', 2), ('c', 3)])",
        "STR dict_keys(['a', 'b', 'c'])",
        "K_AND ['b', 'c']",
        "K_OR ['a', 'b', 'c', 'd']",
        "K_SUB ['a']",
        "K_XOR ['a', 'd']",
        "K_SET ['a']",
        "I_AND [('b', 2)]",
        "I_SUB [('a', 1), ('c', 3)]",
        "DISJ True False False",
        "LIVE 3 3 3 False True True True",
        "LIVE_LIST ['b', 'c', 'z'] [2, 3, 10] [('b', 2), ('c', 3), ('z', 10)]",
        "EQ True True True True",
        "SUB True True True",
        "TUP_OPS [(3, 4)] [((3, 4), 20)]",
        "CLR 0 False False False",
        "UL_EQ True False",
    ]


def test_bug8_dict_view_rejections() -> None:
    with pytest.raises(CompileTypeError, match="not subscriptable"):
        compile_to_asm(
            "def f() -> int:\n"
            "    d: dict[str, int] = {'a': 1}\n"
            "    return d.keys()[0]\n",
            target="win64",
            sdk_path=SDK_DIR,
        )
    with pytest.raises(CompileTypeError, match="dict_values"):
        compile_to_asm(
            "def f() -> None:\n"
            "    d1: dict[str, int] = {'a': 1}\n"
            "    d2: dict[str, int] = {'b': 2}\n"
            "    _x = d1.values() & d2.values()\n",
            target="win64",
            sdk_path=SDK_DIR,
        )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage299_compat_exc_attrs_and_dict_views_win64(tmp_path: Path) -> None:
    missing = (tmp_path / "missing_compat_299.txt").as_posix()
    src = f"""
import json


def check_open():
    try:
        open("{missing}", "r")
    except OSError as e:
        return (e.errno, e.filename == "{missing}", isinstance(e, FileNotFoundError))
    return (0, False, False)


def check_import():
    try:
        raise ImportError("no mod", name="demo_mod")
    except ImportError as e:
        return e.name


def check_json():
    try:
        json.loads('{{\\n  "k": @}}')
    except json.JSONDecodeError as je:
        return (je.lineno, je.pos)
    return (0, 0)


def check_views():
    d1 = {{"a": 1, "b": 2}}
    d2 = {{"b": 2, "c": 3}}
    k1 = d1.keys()
    d1["d"] = 4
    return (len(k1), sorted(k1 & d2.keys()))


def main():
    print("OPEN", check_open())
    print("IMP", check_import())
    print("JSON", check_json())
    print("VIEW", check_views())


main()
"""
    exe = _build_win64(tmp_path, "s299_compat", src, compat=True)
    proc = subprocess.run([str(exe)], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "OPEN (2, True, True)",
        "IMP demo_mod",
        "JSON (2, 9)",
        "VIEW (3, ['b'])",
    ]


@pytest.mark.skipif(not HAS_LINUX64_FASM, reason="FASM not available for linux64 cross-asm")
def test_stage299_linux64_elf64(tmp_path: Path) -> None:
    src = """
import json


def main() -> int:
    try:
        open("/tmp/nonexistent_299.txt", "r")
    except OSError as e:
        print(e.errno, e.filename is not None, isinstance(e, FileNotFoundError))
    try:
        json.loads('{"a": @}')
    except json.JSONDecodeError as je:
        print(je.lineno, je.colno, je.pos, je.msg)
    try:
        raise SystemExit(7)
    except SystemExit as se:
        print(se.code, isinstance(se, Exception))
    d1: dict[str, int] = {"a": 1, "b": 2}
    d2: dict[str, int] = {"b": 2, "c": 3}
    print(sorted(d1.keys() & d2.keys()), sorted(d1.items() - d2.items()))
    return 0


main()
"""
    py_path = tmp_path / "s299_linux.py"
    out_path = tmp_path / "s299_linux"
    py_path.write_text(src, encoding="utf-8")
    res = build_file(
        py_path,
        out_path,
        target="linux64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=False,
    )
    elf = res.assemble_result.output_path.read_bytes()
    assert elf[:4] == b"\x7fELF"
