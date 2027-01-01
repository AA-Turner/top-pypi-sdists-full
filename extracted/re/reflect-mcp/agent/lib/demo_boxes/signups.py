"""The sign-up list: read from the D1 table rtai-worker's form writes."""
from __future__ import annotations

from typing import Any

from . import config

CF_API = "https://api.cloudflare.com/client/v4"


class WorkshopColumnMissing(RuntimeError):
    """``session_signups`` has no ``workshop`` column: rtai-worker's migration is not deployed."""


def _query(sql: str, session: str, post: "Any") -> "list[dict[str, Any]]":
    url = (f"{CF_API}/accounts/{config.read_secret('cloudflare.account_id')}"
           f"/d1/database/{config.D1_DATABASE_ID}/query")
    resp = post(url, json={"sql": sql, "params": [session]}, timeout=30, headers={
        "Authorization": f"Bearer {config.read_secret('cloudflare.api_token')}"})
    if getattr(resp, "status_code", 200) >= 400 and "workshop" in str(getattr(resp, "text", "")):
        raise WorkshopColumnMissing(_MISSING)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("success"):
        if "workshop" in str(data.get("errors")):
            raise WorkshopColumnMissing(_MISSING)
        raise RuntimeError(f"D1 query failed: {data.get('errors')}")
    return data["result"][0]["results"]


_MISSING = (f"{config.D1_TABLE} has no 'workshop' column yet (rtai-worker's migration is "
            "not deployed). Refusing to provision everyone; nothing was synced.")


def fetch_split(session: str = config.SESSION_SLUG, *, include_test: bool = False,
                _post: "Any | None" = None
                ) -> "tuple[list[dict[str, str]], list[dict[str, str]]]":
    """Sign-ups for one session as ``(ticked, skipped)``.

    ``ticked`` are rows with ``workshop = 1``: the people who asked for a box.
    ``skipped`` are the rest. Test rows (``is_test``) are left out unless
    ``include_test``. Raises ``WorkshopColumnMissing`` if the column is absent.
    """
    import requests
    post = _post or requests.post
    base = (f"SELECT email, name, created_at FROM {config.D1_TABLE} "
            "WHERE session_slug = ?" + ("" if include_test else " AND is_test = 0"))
    tail = " ORDER BY created_at, id"

    def clean(rows: "list[dict[str, Any]]") -> "list[dict[str, str]]":
        out = []
        for r in rows:
            email = str(r["email"]).strip().lower()
            if email:
                out.append({"email": email, "name": str(r.get("name") or ""),
                            "created_at": str(r.get("created_at") or "")})
        return out

    ticked = clean(_query(base + " AND workshop = 1" + tail, session, post))
    skipped = clean(_query(base + " AND workshop != 1" + tail, session, post))
    return ticked, skipped


def fetch(session: str = config.SESSION_SLUG, *, include_test: bool = False,
          _post: "Any | None" = None) -> "list[dict[str, str]]":
    """Sign-ups who ticked the workshop box: email, name, created_at."""
    return fetch_split(session, include_test=include_test, _post=_post)[0]
