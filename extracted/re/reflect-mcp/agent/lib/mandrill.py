"""
Mandrill transactional email client for billionairescrimes.com.

Handles outbound transactional sends: corrections-desk replies, originator alerts.
NOT for newsletter delivery — that's Mailchimp Campaigns API.

IMPORTANT: Call verify_domain() before any send. Mandrill will reject messages from
unverified domains. Recheck every 1–6h until valid_signing=True.

Secret file: agent/secrets/mandrill.api_key

Usage:
    from agent.lib.mandrill import MandrillClient
    mc = MandrillClient.from_secret_file()

    # Guard before any send:
    if not mc.verify_domain("billionairescrimes.com"):
        print("domain not yet verified — skipping send")
    else:
        result = mc.send(
            to="reader@example.com",
            from_addr="corrections@billionairescrimes.com",
            from_name="billionaires' crimes corrections",
            subject="Re: your correction",
            text="Thank you for your note...",
            tags=["corrections"],
        )

Quick sanity-check (requires API key + valid domain):
    uv run python -m agent.lib.mandrill ping
    uv run python -m agent.lib.mandrill check-domain billionairescrimes.com

v1 policy: verify_domain() guard is MANDATORY before every send. Log "skipped —
Mandrill domain not verified" and return None when valid_signing=False.

API reference: https://mailchimp.com/developer/transactional/api/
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
_KEY_FILE = _PROJECT_ROOT / "agent" / "secrets" / "mandrill.api_key"
_API_BASE = "https://mandrillapp.com/api/1.0"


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

class MandrillClient:
    """
    Thin wrapper around the Mandrill REST API.

    Always call verify_domain() before send(). Mandrill rejects messages from
    unverified or mis-configured domains silently or with deliverability issues.
    """

    def __init__(self, api_key: str, timeout: float = 20.0):
        self._key = api_key.strip()
        self._timeout = timeout

    @classmethod
    def from_secret_file(cls, key_file: Path | str | None = None) -> "MandrillClient":
        """Build a MandrillClient from agent/secrets/mandrill.api_key."""
        path = Path(key_file) if key_file else _KEY_FILE
        if not path.exists():
            raise FileNotFoundError(
                f"Mandrill API key not found at {path}.\n"
                "Write the key (md-...) from the Mandrill dashboard to that path."
            )
        key = path.read_text().strip()
        if not key:
            raise ValueError(f"API key file is empty: {path}")
        return cls(api_key=key)

    def _post(self, endpoint: str, body: dict[str, Any]) -> Any:
        """POST to Mandrill API, injecting key into body."""
        httpx = _require_httpx()
        payload = {"key": self._key, **body}
        url = f"{_API_BASE}/{endpoint.lstrip('/')}"
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.post(url, json=payload, headers={"Content-Type": "application/json"})
        if not resp.is_success:
            raise MandrillError(resp.status_code, resp.text)
        return resp.json()

    # -----------------------------------------------------------------------
    # Domain verification
    # -----------------------------------------------------------------------

    def verify_domain(self, domain: str) -> bool:
        """
        Check if the domain is verified for sending via Mandrill.

        Returns True only when valid_signing=True. Mandrill rechecks DNS every
        1–6h after records are added. Poll this before any send attempt.

        Example:
            if not mc.verify_domain("billionairescrimes.com"):
                return  # skip send, log, try next wake
        """
        result = self._post("senders/check-domain.json", {"domain": domain})
        valid = bool(result.get("valid_signing", False))
        return valid

    def domain_status(self, domain: str) -> dict[str, Any]:
        """
        Return full domain-check result dict from Mandrill.

        Keys include: domain, spf, dkim, dkim2, dmarc, valid_signing, etc.
        Useful for debugging DNS propagation.
        """
        return self._post("senders/check-domain.json", {"domain": domain})

    # -----------------------------------------------------------------------
    # Send
    # -----------------------------------------------------------------------

    def send(
        self,
        *,
        to: str | list[str],
        from_addr: str,
        from_name: str,
        subject: str,
        text: str,
        tags: list[str] | None = None,
        in_reply_to: str | None = None,
    ) -> list[dict[str, Any]] | None:
        """
        Send a transactional message via Mandrill.

        Returns Mandrill's response list (one dict per recipient), or None if
        the caller's verify_domain() guard prevented the send (not this method's
        job — call verify_domain() yourself before calling send()).

        Args:
            to: recipient email address or list of addresses
            from_addr: sender address (must be on verified domain)
            from_name: sender display name
            subject: message subject line
            text: plain-text body
            tags: optional Mandrill tracking tags (list of strings, max 5)
            in_reply_to: optional Message-ID to thread this reply

        Raises:
            MandrillError: on non-2xx response from Mandrill
        """
        recipients = [to] if isinstance(to, str) else to
        message: dict[str, Any] = {
            "text": text,
            "subject": subject,
            "from_email": from_addr,
            "from_name": from_name,
            "to": [{"email": addr, "type": "to"} for addr in recipients],
        }
        if tags:
            message["tags"] = tags[:5]  # Mandrill cap: 5 tags per message
        if in_reply_to:
            message["headers"] = {"In-Reply-To": in_reply_to}

        result = self._post("messages/send.json", {"message": message})
        return result

    # -----------------------------------------------------------------------
    # Ping / health
    # -----------------------------------------------------------------------

    def ping(self) -> str:
        """
        Call Mandrill's ping endpoint. Returns "PONG!" on success.
        Useful for verifying API key validity.
        """
        result = self._post("users/ping2.json", {})
        return result.get("PING", repr(result))


# ---------------------------------------------------------------------------
# Error
# ---------------------------------------------------------------------------

class MandrillError(Exception):
    def __init__(self, status_code: int, body: str):
        self.status_code = status_code
        self.body = body
        super().__init__(f"Mandrill API error {status_code}: {body}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli(args: list[str]) -> None:
    cmd = args[0] if args else "help"

    if cmd == "help":
        print(__doc__)
        return

    if cmd == "ping":
        mc = MandrillClient.from_secret_file()
        result = mc.ping()
        print(result)
        return

    if cmd == "check-domain":
        domain = args[1] if len(args) > 1 else "billionairescrimes.com"
        mc = MandrillClient.from_secret_file()
        status = mc.domain_status(domain)
        print(json.dumps(status, indent=2))
        valid = status.get("valid_signing", False)
        print(f"\nvalid_signing: {valid}")
        return

    print(f"Unknown command: {cmd}")
    print("Commands: ping, check-domain [domain]")
    sys.exit(1)


if __name__ == "__main__":
    _cli(sys.argv[1:])
