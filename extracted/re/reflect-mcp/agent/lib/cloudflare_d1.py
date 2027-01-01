"""
Cloudflare D1 REST API client for reflection.

Executes SQL queries against a Cloudflare D1 database via the REST API.
Used by corrections-track to poll `corrections_inbox` and
`corrections_reply_history` tables.

Configuration (write secrets once originator provisions the D1 database):
    agent/secrets/cloudflare.account_id          — already present
    agent/secrets/cloudflare.api_key             — already present
    agent/secrets/cloudflare.d1_corrections_db_id — originator must create + write

CLI quick-check:
    uv run python -m agent.lib.cloudflare_d1 ping
    uv run python -m agent.lib.cloudflare_d1 query "SELECT 1 AS ok"
    uv run python -m agent.lib.cloudflare_d1 query "SELECT COUNT(*) FROM corrections_inbox"

API reference:
    https://developers.cloudflare.com/api/resources/d1/subresources/database/methods/query/
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

if not __package__:  # started by path: put the code on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agent.lib.roots import instance_root  # noqa: E402

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

_PROJECT_ROOT = instance_root()
_SECRETS_DIR = _PROJECT_ROOT / "agent" / "secrets"
_CF_API_BASE = "https://api.cloudflare.com/client/v4"


# ---------------------------------------------------------------------------
# Dependency guard
# ---------------------------------------------------------------------------

def _require_httpx():
    try:
        import httpx
        return httpx
    except ImportError:
        raise RuntimeError("httpx is required. Add it: uv add httpx")


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class D1Client:
    """
    Thin Cloudflare D1 REST API client.

    Each query() call is a single SQL statement. D1's REST API supports
    parameterized queries — always use params= to avoid injection.

    Example:
        client = D1Client.from_secret_file()
        rows = client.query(
            "SELECT * FROM corrections_inbox WHERE status = ? LIMIT 50",
            params=["new"],
        )
        for row in rows:
            print(row["from_address"], row["subject"])
    """

    def __init__(
        self,
        account_id: str,
        api_key: str,
        database_id: str,
        email: str | None = None,
        timeout: float = 30.0,
    ):
        self._account_id = account_id.strip()
        self._api_key = api_key.strip()
        self._database_id = database_id.strip()
        self._email = email.strip() if email else None
        self._timeout = timeout

    # -----------------------------------------------------------------------
    # Auth headers
    # -----------------------------------------------------------------------

    def _headers(self) -> dict[str, str]:
        if self._email:
            return {
                "X-Auth-Email": self._email,
                "X-Auth-Key": self._api_key,
                "Content-Type": "application/json",
            }
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    # -----------------------------------------------------------------------
    # Low-level POST
    # -----------------------------------------------------------------------

    def _post(self, path: str, body: dict[str, Any]) -> Any:
        httpx = _require_httpx()
        url = f"{_CF_API_BASE}/{path.lstrip('/')}"
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.post(url, headers=self._headers(), json=body)
        if not resp.is_success:
            raise D1Error(resp.status_code, resp.text)
        data = resp.json()
        if not data.get("success"):
            errors = data.get("errors", [])
            raise D1Error(0, json.dumps(errors))
        return data

    # -----------------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------------

    def query(
        self,
        sql: str,
        params: list[Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Execute a SQL statement. Returns a list of row dicts.

        For writes (UPDATE/INSERT), the list is empty; check meta for
        changes count.

        Args:
            sql:    SQL statement (use ? placeholders for params)
            params: positional parameter list (matches ? placeholders)

        Raises:
            D1Error: on non-2xx response or D1 success=false
        """
        path = (
            f"accounts/{self._account_id}/d1/database/"
            f"{self._database_id}/query"
        )
        body: dict[str, Any] = {"sql": sql}
        if params:
            body["params"] = params

        data = self._post(path, body)
        # D1 REST API returns result as list (one entry per statement)
        results = data.get("result", [])
        if not results:
            return []
        # Single-statement: first result block
        first = results[0]
        return first.get("results", [])

    def execute(
        self,
        sql: str,
        params: list[Any] | None = None,
    ) -> dict[str, Any]:
        """
        Execute a write statement. Returns the meta dict
        (rows_written, last_row_id, changes, etc.).

        Args:
            sql:    SQL statement (use ? placeholders)
            params: positional parameter list

        Raises:
            D1Error: on non-2xx response or D1 success=false
        """
        path = (
            f"accounts/{self._account_id}/d1/database/"
            f"{self._database_id}/query"
        )
        body: dict[str, Any] = {"sql": sql}
        if params:
            body["params"] = params

        data = self._post(path, body)
        results = data.get("result", [])
        if not results:
            return {}
        return results[0].get("meta", {})

    def ping(self) -> bool:
        """Execute SELECT 1 to confirm connectivity. Returns True on success."""
        rows = self.query("SELECT 1 AS ok")
        return bool(rows and rows[0].get("ok") == 1)

    # -----------------------------------------------------------------------
    # Factory
    # -----------------------------------------------------------------------

    @classmethod
    def from_secret_file(
        cls,
        db_id_file: str = "cloudflare.d1_corrections_db_id",
    ) -> "D1Client":
        """
        Build a D1Client from agent/secrets/ files.

        Required:
            agent/secrets/cloudflare.account_id
            agent/secrets/cloudflare.api_key
            agent/secrets/cloudflare.d1_corrections_db_id   ← originator must create

        Optional (enables Global API Key auth instead of Bearer token):
            CLOUDFLARE_EMAIL in agent/secrets/cloudflare.env
        """
        def _read(name: str, required: bool = True) -> str | None:
            path = _SECRETS_DIR / name
            if not path.exists():
                if required:
                    raise FileNotFoundError(
                        f"Missing secret: {path}\n"
                        "Originator: write the value (one line) to that file."
                    )
                return None
            # Take first non-empty, non-comment line — secret files may contain
            # inline annotations after the value (# comments).
            val = next(
                (line.strip() for line in path.read_text().splitlines()
                 if line.strip() and not line.strip().startswith("#")),
                None,
            )
            if not val and required:
                raise ValueError(f"Secret file is empty or all-comments: {path}")
            return val or None

        def _email_from_env() -> str | None:
            env_path = _SECRETS_DIR / "cloudflare.env"
            if not env_path.exists():
                return None
            for line in env_path.read_text().splitlines():
                line = line.strip()
                if line.startswith("CLOUDFLARE_EMAIL="):
                    val = line.split("=", 1)[1].strip()
                    return val or None
            return None

        return cls(
            account_id=_read("cloudflare.account_id"),
            api_key=_read("cloudflare.api_key"),
            database_id=_read(db_id_file),
            email=_email_from_env(),
        )


# ---------------------------------------------------------------------------
# Corrections-specific helpers
# ---------------------------------------------------------------------------

class CorrectionsD1:
    """
    Higher-level helper for the corrections_inbox and
    corrections_reply_history tables.

    All status transitions go through here to keep SQL in one place.

    Table schemas (created by the Cloudflare Email Worker):

        CREATE TABLE corrections_inbox (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            received_at  TEXT NOT NULL,
            from_address TEXT NOT NULL,
            subject      TEXT,
            body         TEXT,
            headers_json TEXT,
            status       TEXT NOT NULL DEFAULT 'new',
            notes        TEXT,
            assigned_dossier_id TEXT,
            classification TEXT,
            reply_sent_at TEXT
        );

        CREATE TABLE corrections_reply_history (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            from_hash       TEXT NOT NULL,    -- sha256(lower(from_address))[:16]
            last_replied_at TEXT NOT NULL,
            reply_subject   TEXT,
            classification  TEXT
        );

    Usage:
        from agent.lib.cloudflare_d1 import CorrectionsD1
        db = CorrectionsD1.from_secret_file()
        new_rows = db.fetch_new(limit=50)
        db.set_status(row_id=1, status="declined", notes="vague complaint")
    """

    def __init__(self, client: D1Client):
        self._db = client

    @classmethod
    def from_secret_file(cls) -> "CorrectionsD1":
        return cls(D1Client.from_secret_file())

    # -----------------------------------------------------------------------
    # Read
    # -----------------------------------------------------------------------

    def fetch_new(self, limit: int = 50) -> list[dict[str, Any]]:
        """Fetch rows with status='new', oldest first."""
        return self._db.query(
            "SELECT * FROM corrections_inbox WHERE status = ? "
            "ORDER BY received_at ASC LIMIT ?",
            params=["new", limit],
        )

    def is_rate_limited(self, from_hash: str, days: int = 7) -> bool:
        """
        Check corrections_reply_history. Returns True if from_hash
        has a reply within the last `days` days.
        """
        rows = self._db.query(
            "SELECT last_replied_at FROM corrections_reply_history "
            "WHERE from_hash = ? "
            "ORDER BY last_replied_at DESC LIMIT 1",
            params=[from_hash],
        )
        if not rows:
            return False
        import datetime
        last = rows[0]["last_replied_at"]
        try:
            ts = datetime.datetime.fromisoformat(last.replace("Z", "+00:00"))
            cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
            return ts > cutoff
        except (ValueError, AttributeError):
            return False

    # -----------------------------------------------------------------------
    # Write
    # -----------------------------------------------------------------------

    def set_status(
        self,
        row_id: int,
        status: str,
        *,
        notes: str | None = None,
        classification: str | None = None,
        assigned_dossier_id: str | None = None,
    ) -> None:
        """
        Update status (and optional fields) on a corrections_inbox row.

        Valid status values: new | accepted | declined | dropped |
                             rate-limited | escalated | send_failed |
                             quarantined_outbound
        """
        sets = ["status = ?"]
        params: list[Any] = [status]

        if notes is not None:
            sets.append("notes = ?")
            params.append(notes)
        if classification is not None:
            sets.append("classification = ?")
            params.append(classification)
        if assigned_dossier_id is not None:
            sets.append("assigned_dossier_id = ?")
            params.append(assigned_dossier_id)

        params.append(row_id)
        self._db.execute(
            f"UPDATE corrections_inbox SET {', '.join(sets)} WHERE id = ?",
            params=params,
        )

    def record_reply(
        self,
        from_hash: str,
        subject: str | None = None,
        classification: str | None = None,
    ) -> None:
        """
        Upsert into corrections_reply_history after a reply is sent.
        Keyed by from_hash; updates last_replied_at on conflict.
        """
        import datetime
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        self._db.execute(
            """
            INSERT INTO corrections_reply_history
                (from_hash, last_replied_at, reply_subject, classification)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(from_hash) DO UPDATE SET
                last_replied_at = excluded.last_replied_at,
                reply_subject   = excluded.reply_subject,
                classification  = excluded.classification
            """,
            params=[from_hash, now, subject, classification],
        )

    def mark_reply_sent(self, row_id: int) -> None:
        """Set reply_sent_at = now on a corrections_inbox row."""
        import datetime
        now = datetime.datetime.now(datetime.timezone.utc).isoformat()
        self._db.execute(
            "UPDATE corrections_inbox SET reply_sent_at = ? WHERE id = ?",
            params=[now, row_id],
        )


# ---------------------------------------------------------------------------
# Error
# ---------------------------------------------------------------------------

class D1Error(Exception):
    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"D1 API error {status_code}: {body}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli(args: list[str]) -> None:
    cmd = args[0] if args else "help"

    if cmd == "help":
        print(__doc__)
        return

    if cmd == "ping":
        client = D1Client.from_secret_file()
        ok = client.ping()
        print("PONG" if ok else "FAIL")
        return

    if cmd == "query":
        sql = args[1] if len(args) > 1 else "SELECT 1"
        client = D1Client.from_secret_file()
        rows = client.query(sql)
        print(json.dumps(rows, indent=2))
        print(f"\n{len(rows)} row(s)")
        return

    if cmd == "fetch-new":
        db = CorrectionsD1.from_secret_file()
        rows = db.fetch_new(limit=20)
        print(json.dumps(rows, indent=2))
        print(f"\n{len(rows)} new correction(s)")
        return

    print(f"Unknown command: {cmd}")
    print("Commands: ping, query <sql>, fetch-new")
    sys.exit(1)


if __name__ == "__main__":
    _cli(sys.argv[1:])
