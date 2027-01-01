"""Shared client factory for CLI commands."""

from __future__ import annotations

from typing import Optional

from cekura._client import Cekura
from cekura.cli._config import get_api_key, get_base_url, get_bearer_token
from cekura.cli._output import print_error

_client: Optional[Cekura] = None


def get_client() -> Cekura:
    global _client
    if _client is not None:
        return _client

    base_url = get_base_url()

    # OAuth tokens take priority; API key is fallback
    bearer = get_bearer_token(api_url=base_url)
    if bearer:
        _client = Cekura(bearer_token=bearer, base_url=base_url, client_source="cli")
        return _client

    api_key = get_api_key()
    if api_key:
        _client = Cekura(api_key=api_key, base_url=base_url, client_source="cli")
        return _client

    print_error(
        "Not authenticated. Run 'cekura auth login' or set CEKURA_API_KEY environment variable."
    )
    raise SystemExit(2)
