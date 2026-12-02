"""Jira authentication — credential validation and OAuth client-credentials exchange.

Extracted from sync_stories_to_jira.py (METH-10). All public names are
re-exported from sync_stories_to_jira for backward compatibility.

OAuth client credentials (``JIRA_OAUTH_CLIENT_ID`` + ``JIRA_OAUTH_CLIENT_SECRET``
against the ``JIRA_CLOUD_ID`` tenant) are the only supported Jira auth path;
basic auth, a pre-minted ``JIRA_OAUTH_ACCESS_TOKEN``, and the ``JIRA_ADMIN_TOKEN``
alias were retired in METH-61.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Mapping
from urllib.parse import urlsplit

import requests

logger = logging.getLogger(__name__)

JIRA_OAUTH_TOKEN_URL = "https://api.atlassian.com/oauth/token"


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class JiraAuthConfig:
    """Resolved Jira auth settings for one sync invocation."""

    base_url: str
    oauth_access_token: str = ""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _safe_base_host_path(base_url: str) -> str:
    parsed = urlsplit(base_url)
    host_path = parsed.netloc
    if parsed.path:
        host_path = f"{host_path}{parsed.path.rstrip('/')}"
    return host_path or base_url.rstrip("/")


def _normalize_secret_value(name: str, value: str) -> str:
    normalized = value.strip()
    if "\n" in normalized or "\r" in normalized:
        raise ValueError(f"{name} must not contain embedded newlines.")
    return normalized


def _safe_response_body_snippet(body: str, redactions: tuple[str, ...]) -> str:
    snippet = body.strip()
    for redaction in redactions:
        if redaction:
            snippet = snippet.replace(redaction, "[redacted]")
    snippet = (
        snippet.replace("\\", "\\\\")
        .replace("\r", "\\r")
        .replace("\n", "\\n")
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace('"', '\\"')
        .replace("'", "\\'")
    )
    if not snippet:
        return "[empty]"
    if len(snippet) > 500:
        return f"{snippet[:500]}..."
    return snippet


# ---------------------------------------------------------------------------
# OAuth client-credentials exchange
# ---------------------------------------------------------------------------


def _exchange_jira_oauth_client_credentials(client_id: str, client_secret: str) -> str:
    resp = requests.post(
        JIRA_OAUTH_TOKEN_URL,
        json={
            "grant_type": "client_credentials",
            "client_id": client_id,
            "client_secret": client_secret,
        },
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        timeout=30,
    )
    if not 200 <= resp.status_code < 300:
        snippet = _safe_response_body_snippet(resp.text, (client_id, client_secret))
        raise ValueError(
            f"Jira OAuth token exchange failed with status {resp.status_code}: {snippet}"
        )
    data = resp.json()
    if not isinstance(data, dict):
        raise ValueError("Jira OAuth token endpoint returned a non-object response.")
    access_token = data.get("access_token")
    if not isinstance(access_token, str):
        raise ValueError("Jira OAuth token endpoint response did not include access_token.")
    normalized_token = _normalize_secret_value("Jira OAuth access token", access_token)
    if not normalized_token:
        raise ValueError("Jira OAuth token endpoint returned an empty access_token.")
    logger.info("Exchanged Jira OAuth client credentials for an access token.")
    return normalized_token


# ---------------------------------------------------------------------------
# Auth config resolution
# ---------------------------------------------------------------------------


def resolve_jira_auth_config(
    environ: Mapping[str, str],
    *,
    dry_run: bool,
) -> JiraAuthConfig:
    """Resolve Jira OAuth client credentials from environment variables."""
    del dry_run  # credentials are required for every mode of operation
    cloud_id = environ.get("JIRA_CLOUD_ID", "").strip().strip("/")
    oauth_client_id = _normalize_secret_value(
        "JIRA_OAUTH_CLIENT_ID",
        environ.get("JIRA_OAUTH_CLIENT_ID", ""),
    )
    oauth_client_secret = _normalize_secret_value(
        "JIRA_OAUTH_CLIENT_SECRET",
        environ.get("JIRA_OAUTH_CLIENT_SECRET", ""),
    )
    if not cloud_id:
        raise ValueError("JIRA_CLOUD_ID must be set for Jira OAuth client-credentials auth.")
    if not oauth_client_id or not oauth_client_secret:
        raise ValueError(
            "Jira auth requires both JIRA_OAUTH_CLIENT_ID and JIRA_OAUTH_CLIENT_SECRET. "
            "OAuth client credentials are the only supported Jira auth path."
        )
    oauth_access_token = _exchange_jira_oauth_client_credentials(
        oauth_client_id,
        oauth_client_secret,
    )
    return JiraAuthConfig(
        base_url=f"https://api.atlassian.com/ex/jira/{cloud_id}",
        oauth_access_token=oauth_access_token,
    )
