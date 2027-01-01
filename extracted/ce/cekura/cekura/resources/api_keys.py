"""API keys resource — create new Cekura API keys."""

from __future__ import annotations

from typing import Any, Dict

from cekura.resources._base import SyncResource, make_async


class ApiKeys(SyncResource):
    def create(self, **data: Any) -> Dict[str, Any]:
        """Create a new API key.

        Note: this endpoint requires a bearer token (Supabase JWT) — API key
        auth cannot mint new API keys. Pass `bearer_token=` to the Cekura client.
        """
        return self._http.request("POST", "/user/api/v1/user-api-key", json_body=data)


AsyncApiKeys = make_async(ApiKeys)
