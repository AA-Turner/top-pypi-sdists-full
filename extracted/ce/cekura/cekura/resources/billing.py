"""Billing resource — read-only billing info for the current organization."""

from __future__ import annotations

from typing import Any, Dict

from cekura.resources._base import SyncResource, make_async


class Billing(SyncResource):
    def info(self, **params: Any) -> Dict[str, Any]:
        """Retrieve billing info (plan, usage, balance) for the current org."""
        return self._http.request("GET", "/test_framework/billing/info", params=params)


AsyncBilling = make_async(Billing)
