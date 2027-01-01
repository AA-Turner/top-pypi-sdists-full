"""
Buttondown API client for Governance Signal.

Pre-built and ready to activate the moment the API key arrives at:
    agent/secrets/buttondown.api_key

Usage (once key is present):
    from agent.lib.buttondown import ButtondownClient, client_from_key_file
    bd = client_from_key_file()        # reads key from standard path
    bd = ButtondownClient(api_key="…") # or pass directly

Quick sanity-check (requires API key):
    uv run python -m agent.lib.buttondown ping
    uv run python -m agent.lib.buttondown subscribers
    uv run python -m agent.lib.buttondown import-local   # uploads local subscribers.jsonl

API reference: https://docs.buttondown.email/api-reference/introduction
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
# Standard paths
# ---------------------------------------------------------------------------

_PROJECT_ROOT = instance_root()
_KEY_FILE = _PROJECT_ROOT / "agent" / "secrets" / "buttondown.api_key"
_SUBSCRIBERS_FILE = _PROJECT_ROOT / "agent" / "data" / "subscribers.jsonl"
_API_BASE = "https://api.buttondown.email/v1"


# ---------------------------------------------------------------------------
# Dependency guard
# ---------------------------------------------------------------------------

def _require_httpx():
    try:
        import httpx
        return httpx
    except ImportError:
        raise RuntimeError(
            "httpx is required for ButtondownClient. "
            "Add it: uv add httpx"
        )


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class ButtondownClient:
    """
    Thin wrapper around the Buttondown REST API.

    All methods return parsed dicts/lists. They raise ButtondownError on
    non-2xx responses — never swallow errors silently.
    """

    def __init__(self, api_key: str, timeout: float = 20.0):
        self._key = api_key.strip()
        self._timeout = timeout

    # -----------------------------------------------------------------------
    # Internal
    # -----------------------------------------------------------------------

    def _headers(self) -> dict:
        return {
            "Authorization": f"Token {self._key}",
            "Content-Type": "application/json",
            # Required by Buttondown when creating emails with status 'about_to_send'.
            # Harmless on read endpoints; eliminates the need to thread it per-call.
            "X-Buttondown-Live-Dangerously": "true",
        }

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json_body: Any = None,
    ) -> Any:
        httpx = _require_httpx()
        url = f"{_API_BASE}/{path.lstrip('/')}"
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.request(
                method,
                url,
                headers=self._headers(),
                params=params,
                json=json_body,
            )
        if not resp.is_success:
            raise ButtondownError(resp.status_code, resp.text)
        if resp.content:
            return resp.json()
        return None

    def _paginate(self, path: str, params: dict | None = None) -> list[dict]:
        """Fetch all pages of a paginated endpoint."""
        results: list[dict] = []
        page = 1
        p = dict(params or {})
        while True:
            p["page"] = page
            data = self._request("GET", path, params=p)
            batch = data.get("results", [])
            results.extend(batch)
            # Buttondown uses count + results; no next-page token
            if len(results) >= data.get("count", len(results)):
                break
            if not batch:
                break
            page += 1
        return results

    # -----------------------------------------------------------------------
    # Ping / health
    # -----------------------------------------------------------------------

    def ping(self) -> dict:
        """Verify the key is valid. Returns newsletter metadata."""
        return self._request("GET", "/ping")

    # -----------------------------------------------------------------------
    # Subscribers
    # -----------------------------------------------------------------------

    def list_subscribers(self, subscriber_type: str = "regular") -> list[dict]:
        """
        List subscribers by type.

        Types: 'regular', 'premium', 'unactivated', 'unsubscribed', 'removed', 'spammy'
        Default: 'regular' (active subscribers only).
        """
        return self._paginate("/subscribers", {"type": subscriber_type})

    def get_subscriber_by_email(self, email: str) -> dict | None:
        """Find a subscriber by email. Returns None if not found."""
        results = self._paginate("/subscribers", {"email": email})
        if results:
            return results[0]
        return None

    def subscribe(
        self,
        email: str,
        *,
        tags: list[str] | None = None,
        notes: str = "",
        source: str = "api",
    ) -> dict:
        """
        Add a subscriber. Returns the created subscriber object.

        Raises ButtondownError if the request fails (e.g. already subscribed
        with a conflicting status — Buttondown handles re-subscribes gracefully
        for most cases).
        """
        payload: dict[str, Any] = {"email": email.strip().lower()}
        if tags:
            payload["tags"] = tags
        if notes:
            payload["notes"] = notes
        if source:
            payload["utm_source"] = source
        return self._request("POST", "/subscribers", json_body=payload)

    def unsubscribe(self, email: str) -> dict | None:
        """
        Mark a subscriber as unsubscribed. Returns updated subscriber or None
        if not found.
        """
        sub = self.get_subscriber_by_email(email)
        if not sub:
            return None
        return self._request(
            "PATCH",
            f"/subscribers/{sub['id']}",
            json_body={"subscriber_type": "unsubscribed"},
        )

    def bulk_import(
        self,
        emails: list[str],
        *,
        tags: list[str] | None = None,
        source: str = "local-import",
    ) -> dict:
        """
        Import multiple subscribers in a single API call.

        Uses Buttondown's bulk import endpoint. Returns the job status object.
        """
        payload: dict[str, Any] = {
            "subscribers": [
                {"email": e.strip().lower(), "utm_source": source}
                for e in emails
            ]
        }
        if tags:
            payload["tags"] = tags
        return self._request("POST", "/subscribers/bulk_import", json_body=payload)

    def import_from_local_store(
        self,
        *,
        tags: list[str] | None = None,
        dry_run: bool = False,
    ) -> dict:
        """
        Read agent/data/subscribers.jsonl and bulk-import active subscribers
        to Buttondown.

        dry_run=True prints the emails without uploading.
        Returns {'imported': N, 'skipped': N, 'dry_run': bool}.
        """
        if not _SUBSCRIBERS_FILE.exists():
            return {"imported": 0, "skipped": 0, "dry_run": dry_run, "error": "no local store"}

        emails: list[str] = []
        skipped = 0
        with _SUBSCRIBERS_FILE.open() as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                    if entry.get("status") == "active":
                        emails.append(entry["email"])
                    else:
                        skipped += 1
                except json.JSONDecodeError:
                    skipped += 1

        if dry_run:
            for e in emails:
                print(f"  [dry-run] would import: {e}", file=sys.stderr)
            return {"imported": len(emails), "skipped": skipped, "dry_run": True}

        if not emails:
            return {"imported": 0, "skipped": skipped, "dry_run": False}

        result = self.bulk_import(emails, tags=tags or ["local-import"])
        return {"imported": len(emails), "skipped": skipped, "dry_run": False, "job": result}

    # -----------------------------------------------------------------------
    # Emails (broadcasts)
    # -----------------------------------------------------------------------

    def list_emails(self) -> list[dict]:
        """List all past and draft emails/broadcasts."""
        return self._paginate("/emails")

    def create_email_draft(
        self,
        subject: str,
        body: str,
        *,
        description: str = "",
    ) -> dict:
        """
        Create an email as a draft. Does NOT send. Returns the created email object.

        body: Markdown or HTML. Buttondown renders both.
        """
        payload: dict[str, Any] = {
            "subject": subject,
            "body": body,
            "status": "draft",
        }
        if description:
            payload["description"] = description
        return self._request("POST", "/emails", json_body=payload)

    def send_email(self, email_id: str) -> dict:
        """
        Transition a draft email to 'about_to_send' which dispatches it.
        Returns the updated email object.
        """
        return self._request(
            "PATCH",
            f"/emails/{email_id}",
            json_body={"status": "about_to_send"},
        )

    def create_and_send_email(
        self,
        subject: str,
        body: str,
        *,
        description: str = "",
    ) -> dict:
        """
        Create a broadcast and send it in one call.

        Prefer create_email_draft + review + send_email for production use.
        This is a convenience method for automated pipelines with tested content.
        """
        payload: dict[str, Any] = {
            "subject": subject,
            "body": body,
            "status": "about_to_send",
        }
        if description:
            payload["description"] = description
        return self._request("POST", "/emails", json_body=payload)


# ---------------------------------------------------------------------------
# Error
# ---------------------------------------------------------------------------

class ButtondownError(Exception):
    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"Buttondown API error {status_code}: {body}")


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def client_from_key_file(key_file: Path | str | None = None) -> ButtondownClient:
    """
    Build a ButtondownClient from the standard key file location:
        agent/secrets/buttondown.api_key

    Raises FileNotFoundError with a clear message if the key hasn't arrived yet.
    """
    path = Path(key_file) if key_file else _KEY_FILE
    if not path.exists():
        raise FileNotFoundError(
            f"Buttondown API key not found at {path}.\n"
            f"Drop the key (just the key, no newlines) at that path and retry.\n"
            f"Originator: set up at https://buttondown.email/settings/api-keys"
        )
    key = path.read_text().strip()
    if not key:
        raise ValueError(f"API key file is empty: {path}")
    return ButtondownClient(api_key=key)


# ---------------------------------------------------------------------------
# CLI (for quick testing / one-off ops)
# ---------------------------------------------------------------------------

def _cli(args: list[str]) -> None:
    cmd = args[0] if args else "help"

    if cmd == "help":
        print(__doc__)
        return

    if cmd == "ping":
        bd = client_from_key_file()
        result = bd.ping()
        print(json.dumps(result, indent=2))
        return

    if cmd == "subscribers":
        bd = client_from_key_file()
        subs = bd.list_subscribers()
        print(f"{len(subs)} active subscriber(s)")
        for s in subs:
            print(f"  {s.get('email')}  [{s.get('creation_date', '')[:10]}]")
        return

    if cmd == "import-local":
        dry = "--dry-run" in args
        bd = client_from_key_file()
        result = bd.import_from_local_store(dry_run=dry)
        print(json.dumps(result, indent=2))
        return

    if cmd == "emails":
        bd = client_from_key_file()
        emails = bd.list_emails()
        print(f"{len(emails)} email(s)")
        for e in emails:
            print(f"  [{e.get('status')}] {e.get('subject')}  ({e.get('id')})")
        return

    print(f"Unknown command: {cmd}")
    print("Commands: ping, subscribers, import-local [--dry-run], emails")
    sys.exit(1)


if __name__ == "__main__":
    _cli(sys.argv[1:])
