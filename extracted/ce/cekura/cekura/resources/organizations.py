"""Organizations resource — read the current user's organizations."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class Organizations(SyncResource):
    def list(self, **params: Any) -> List[Dict[str, Any]]:
        """List organizations the current user belongs to.

        Note: this endpoint typically requires a bearer token (Supabase JWT)
        rather than an API key — pass `bearer_token=` to the Cekura client.
        """
        return self._http.request("GET", "/user/organizations", params=params)

    def list_v2(self, **params: Any) -> Dict[str, Any]:
        """List organizations, paginated and searchable.

        Same rows as :meth:`list`, wrapped in a paginated envelope. Accepts
        ``search``, ``page``, and ``page_size``.

        Note: like :meth:`list`, this usually requires a bearer token rather
        than an API key.
        """
        # Explicit path() route — the trailing slash is required.
        return self._http.request("GET", "/user/v2/organizations/", params=params)


AsyncOrganizations = make_async(Organizations)
