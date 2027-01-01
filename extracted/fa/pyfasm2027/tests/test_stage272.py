"""Stage 272 tests: FastAPI cookies/headers/status/CORSMiddleware/Depends HTTPException,
bytes strip/lstrip/rstrip, fast PBKDF2-HMAC-SHA256, sqlite3 arithmetic UPDATE & empty-string
sentinel fidelity, and JsonValue compat helpers (Win64 strict + compat + Linux64).
"""

from __future__ import annotations

import hashlib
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
def test_stage272_strict_fastapi_headers_cookies_bytes_pbkdf2(tmp_path: Path) -> None:
    expected_dk = hashlib.pbkdf2_hmac("sha256", b"password", b"salt", 2048, dklen=32).hex()
    src = """
import hashlib
from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware


def main() -> None:
    raw: bytes = b"  ==hello==  "
    print(raw.strip().decode("ascii"))
    print(raw.strip().rstrip(b"=").decode("ascii"))
    print(raw.strip().lstrip(b"=").decode("ascii"))

    dk: bytes = hashlib.pbkdf2_hmac("sha256", b"password", b"salt", 2048)
    print(dk.hex())

    _mw: CORSMiddleware = CORSMiddleware()
    print(status.HTTP_201_CREATED, status.HTTP_401_UNAUTHORIZED, _mw is not None)

    hdrs: dict[str, str] = {"Authorization": "Bearer abc", "Cookie": "sid=xyz; a=1"}
    req: Request = Request("GET", "/check", hdrs, "")
    print(
        req.headers.get("authorization", ""),
        req.headers.get("AUTHORIZATION", ""),
        req.cookies.get("sid", ""),
    )

    resp: Response = Response("ok", 200, "text/plain; charset=utf-8", {"X-Custom": "yes"})
    resp.set_cookie("sid", "xyz", 60, True, "lax")
    resp.delete_cookie("old")
    app: FastAPI = FastAPI("t", "1.0", "")
    app.add_middleware(0)
    formatted: str = app.handle_raw("GET /openapi.json HTTP/1.1\\r\\nHost: x\\r\\n\\r\\n")
    print("openapi" in formatted, len(resp.set_cookies), resp.headers.get("X-Custom", ""))


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s272_strict", src, compat=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "==hello==",
        "==hello",
        "hello==",
        expected_dk,
        "201 401 True",
        "Bearer abc Bearer abc xyz",
        "True 2 yes",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage272_compat_fastapi_depends_sqlite_json(tmp_path: Path) -> None:
    src = """
import base64
import hashlib
import hmac
import json
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field


@contextmanager
def get_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


class ItemIn(BaseModel):
    name: str = Field(..., min_length=1)
    note: str = Field(default="")


app = FastAPI(title="Demo", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"])


@app.on_event("startup")
def on_startup() -> None:
    with get_db() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS items "
            "(id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, note TEXT, views INTEGER DEFAULT 0)"
        )


def require_user(request: Request) -> Dict[str, Any]:
    tok = request.headers.get("Authorization", "")
    if not tok.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="no auth")
    return {"sub": tok[7:]}


@app.post("/items", status_code=201)
def create_item(data: ItemIn, response: Response):
    response.set_cookie(key="last", value=data.name, httponly=True, samesite="lax", max_age=30)
    return {"ok": True, "dump": data.model_dump()}


@app.get("/me")
def get_me(user: Dict[str, Any] = Depends(require_user)):
    return {"user": user}


def main() -> None:
    sig = hmac.new(b"k", b"m", hashlib.sha256).hexdigest()
    enc = base64.urlsafe_b64encode(b"hi!").rstrip(b"=").decode("ascii")
    dec = base64.urlsafe_b64decode(enc + "=" * (-len(enc) % 4)).decode("ascii")
    print(len(sig), dec)

    with get_db() as conn:
        conn.execute(
            "CREATE TABLE pages "
            "(id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT, note TEXT, views INTEGER DEFAULT 0)"
        )
        conn.execute("INSERT INTO pages (slug, note, views) VALUES (?, ?, 10)", ("home", ""))
        conn.execute("UPDATE pages SET views = views + 3 WHERE slug = ?", ("home",))
        row = conn.execute("SELECT * FROM pages WHERE slug = ?", ("home",)).fetchone()
        cnt = conn.execute("SELECT COUNT(*) AS c FROM pages").fetchone()["c"]
        if row:
            d = dict(row)
            d["flag"] = bool(d["views"])
            empty_ok = (d["note"] == "")
            chosen = "fallback" if False else d["slug"]
            print(cnt == 1, empty_ok, chosen, json.dumps({"rows": [d]}))

    r_unauth = app.handle_raw("GET /me HTTP/1.1\\r\\nHost: x\\r\\n\\r\\n")
    r_auth = app.handle_raw(
        "GET /me HTTP/1.1\\r\\nHost: x\\r\\nAuthorization: Bearer admin\\r\\n\\r\\n"
    )
    r_post = app.handle_raw(
        "POST /items HTTP/1.1\\r\\nHost: x\\r\\n"
        'Content-Type: application/json\\r\\n\\r\\n{"name": "box"}'
    )
    print(
        "401 Unauthorized" in r_unauth,
        "admin" in r_auth,
        "201 Created" in r_post,
        "Set-Cookie: last=box" in r_post,
    )


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s272_compat", src, compat=True)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    lines = proc.stdout.strip().splitlines()
    assert lines[0] == "64 hi!", lines
    assert lines[1].startswith("True True home "), lines
    assert '"flag": true' in lines[1], lines
    assert '"views": 13' in lines[1], lines
    assert '"note": ""' in lines[1], lines
    assert lines[2] == "True True True True", lines


def test_stage272_linux64_cross_compile() -> None:
    src = """
import hashlib
from fastapi import FastAPI, Request, Response, status


def main() -> None:
    dk: bytes = hashlib.pbkdf2_hmac("sha256", b"pw", b"s", 16)
    r: Response = Response(dk.hex(), status.HTTP_200_OK)
    r.set_cookie("a", "b")
    req: Request = Request("GET", "/", {"Authorization": "Bearer x"}, "")
    print(len(req.headers.get("authorization", "")), len(r.set_cookies))
"""
    _ir, res = compile_to_asm(src, target="linux64", sdk_path=SDK_DIR, compat=False)
    assert "format ELF64" in res.asm
    assert "mod_hashlib__pbkdf2_hmac" in res.asm
