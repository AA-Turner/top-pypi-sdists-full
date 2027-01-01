"""Phone numbers resource — currently exposes inbound number listing."""

from __future__ import annotations

from typing import Any, Dict, List

from cekura.resources._base import SyncResource, make_async


class PhoneNumbers(SyncResource):
    def inbound(self, **params: Any) -> List[Dict[str, Any]]:
        """List inbound phone numbers."""
        return self._http.request(
            "GET", "/test_framework/v1/phone-numbers/inbound", params=params
        )


AsyncPhoneNumbers = make_async(PhoneNumbers)
