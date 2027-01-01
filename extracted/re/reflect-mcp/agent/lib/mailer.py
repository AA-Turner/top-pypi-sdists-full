"""
Brand-agnostic mailer client for reflection-owned brands.

Resolves brand → mailer Worker URL + bearer token and POSTs to that brand's
mailer Worker /enqueue endpoint. The Mandrill API key is NEVER read here —
it lives only inside each brand's Worker. The trust boundary per brand is the
point: a compromised substrate cannot send mail directly for any brand,
only enqueue through the Worker layer.

Per-brand secret pair (read from agent/secrets/):
    <brand>-mailer.url       — base URL of the brand's mailer Worker
    <brand>-mailer.bearer    — shared bearer for /enqueue and /send

Currently supported brand: "reflecttech" (mailer.reflecttech.ai).

Usage:
    from agent.lib.mailer import MailerClient
    mc = MailerClient.for_brand("reflecttech")

    # Async enqueue (cron drainer will deliver, 1–5 min latency):
    mc.enqueue(
        to="user@example.com",
        subject="Welcome",
        text="Plain body...",
        tags=["welcome"],
    )

    # Synchronous send (Worker enqueues + drains immediately):
    mc.send(
        to="user@example.com",
        subject="Password reset",
        text="Reset link: ...",
    )

Quick smoke test (requires deployed Worker + secrets):
    uv run python -m agent.lib.mailer ping reflecttech
    uv run python -m agent.lib.mailer send reflecttech you@example.com "test"

Design: design.reflecttech-email-send-architecture-options~9396cdd2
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
_SECRETS_DIR = _PROJECT_ROOT / "agent" / "secrets"


# ---------------------------------------------------------------------------
# Dependency guard
# ---------------------------------------------------------------------------

def _require_httpx():
    try:
        import httpx
        return httpx
    except ImportError as exc:
        raise RuntimeError("httpx is required. Add it: uv add httpx") from exc


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class MailerError(Exception):
    """Raised when the mailer Worker returns a non-2xx response."""

    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"Mailer Worker error {status_code}: {body}")


class MailerClient:
    """
    Thin client for a brand's mailer Worker.

    Does NOT touch Mandrill directly — POSTs to the brand's Worker, which
    is the sole holder of that brand's Mandrill key.
    """

    def __init__(self, base_url: str, bearer: str, timeout: float = 20.0):
        self._base_url = base_url.rstrip("/")
        self._bearer = bearer.strip()
        self._timeout = timeout

    @classmethod
    def for_brand(cls, brand: str) -> "MailerClient":
        """
        Resolve secrets/<brand>-mailer.url and secrets/<brand>-mailer.bearer
        and return a configured client.
        """
        url_path = _SECRETS_DIR / f"{brand}-mailer.url"
        bearer_path = _SECRETS_DIR / f"{brand}-mailer.bearer"
        if not url_path.exists():
            raise FileNotFoundError(
                f"Mailer URL not configured for brand={brand!r}.\n"
                f"Expected: {url_path}"
            )
        if not bearer_path.exists():
            raise FileNotFoundError(
                f"Mailer bearer not configured for brand={brand!r}.\n"
                f"Expected: {bearer_path}"
            )
        url = url_path.read_text().strip()
        bearer = bearer_path.read_text().strip()
        if not url or not bearer:
            raise ValueError(
                f"Empty mailer secret for brand={brand!r} "
                f"(url={bool(url)} bearer={bool(bearer)})"
            )
        return cls(base_url=url, bearer=bearer)

    # ------------------------------------------------------------------
    # HTTP plumbing
    # ------------------------------------------------------------------

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        httpx = _require_httpx()
        url = f"{self._base_url}/{path.lstrip('/')}"
        headers = {
            "authorization": f"Bearer {self._bearer}",
            "content-type": "application/json",
        }
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.post(url, json=body, headers=headers)
        if not resp.is_success:
            raise MailerError(resp.status_code, resp.text)
        result = resp.json()
        if not isinstance(result, dict):
            raise MailerError(resp.status_code, f"non-object body: {result!r}")
        return result

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def health(self) -> dict[str, Any]:
        """Hit /health on the brand's mailer Worker."""
        httpx = _require_httpx()
        url = f"{self._base_url}/health"
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.get(url)
        if not resp.is_success:
            raise MailerError(resp.status_code, resp.text)
        return resp.json()

    def enqueue(
        self,
        *,
        to: str,
        subject: str,
        text: str | None = None,
        html: str | None = None,
        from_addr: str | None = None,
        from_name: str | None = None,
        in_reply_to: str | None = None,
        message_id: str | None = None,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Enqueue a message into the brand's outbound queue.

        Returns the Worker's response (typically {ok: true, id: <row_id>}).
        Delivery happens on the next cron tick (1–5 min latency).

        message_id: custom Message-ID header (e.g. for inbox reply threading).
        in_reply_to: sets Reply-To header so the recipient's mail client
            replies to the inbox+{tid8}@... reply address.
        """
        body: dict[str, Any] = {"to": to, "subject": subject}
        if text is not None:
            body["text"] = text
        if html is not None:
            body["html"] = html
        if from_addr is not None:
            body["from"] = from_addr
        if from_name is not None:
            body["from_name"] = from_name
        if in_reply_to is not None:
            body["in_reply_to"] = in_reply_to
        if message_id is not None:
            body["message_id"] = message_id
        if tags:
            body["tags"] = tags[:5]
        return self._post("/enqueue", body)

    def send(
        self,
        *,
        to: str,
        subject: str,
        text: str | None = None,
        html: str | None = None,
        from_addr: str | None = None,
        from_name: str | None = None,
        in_reply_to: str | None = None,
        message_id: str | None = None,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Enqueue and immediately drain via Mandrill (sync delivery).

        Use for time-sensitive sends (password reset, magic links). For
        non-urgent mail prefer enqueue() so it benefits from the cron retry
        loop.

        message_id: custom Message-ID header (e.g. for inbox reply threading).
        in_reply_to: sets Reply-To header so the recipient's mail client
            replies to the inbox+{tid8}@... reply address.
        """
        body: dict[str, Any] = {"to": to, "subject": subject}
        if text is not None:
            body["text"] = text
        if html is not None:
            body["html"] = html
        if from_addr is not None:
            body["from"] = from_addr
        if from_name is not None:
            body["from_name"] = from_name
        if in_reply_to is not None:
            body["in_reply_to"] = in_reply_to
        if message_id is not None:
            body["message_id"] = message_id
        if tags:
            body["tags"] = tags[:5]
        return self._post("/send", body)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli(args: list[str]) -> None:
    cmd = args[0] if args else "help"

    if cmd == "help" or cmd == "-h" or cmd == "--help":
        print(__doc__)
        return

    if cmd == "ping":
        brand = args[1] if len(args) > 1 else "reflecttech"
        mc = MailerClient.for_brand(brand)
        print(json.dumps(mc.health(), indent=2))
        return

    if cmd == "enqueue" or cmd == "send":
        if len(args) < 4:
            print(f"Usage: {cmd} <brand> <to> <subject> [text]")
            sys.exit(2)
        brand, to, subject = args[1], args[2], args[3]
        text = args[4] if len(args) > 4 else f"Test message ({cmd}) from agent.lib.mailer."
        mc = MailerClient.for_brand(brand)
        op = mc.enqueue if cmd == "enqueue" else mc.send
        result = op(to=to, subject=subject, text=text, tags=["smoke-test"])
        print(json.dumps(result, indent=2))
        return

    print(f"Unknown command: {cmd}")
    print("Commands: ping <brand>, enqueue <brand> <to> <subject> [text], send <brand> <to> <subject> [text]")
    sys.exit(1)


if __name__ == "__main__":
    _cli(sys.argv[1:])
