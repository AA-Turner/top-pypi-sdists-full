from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminPanelLicenceSummary")


@_attrs_define
class AdminPanelLicenceSummary:
    """
    Attributes:
        scanned (int): ⛔⛔ Rows the query actually returned. Read this BEFORE any of the counts below: zero here means
            the read saw nothing, which is a different fact from a healthy estate and must never render as one.
        failed (int): Purchases that did not activate — a charge with nothing behind it.
        suspended (int): Paused for non-payment. ⛔ Not a fault: it returns automatically when the account is back in
            good standing. Counted so its absence is not read as health.
        active (int):
        pending (int): ⛔ Still billing. The supplier charges from the moment the purchase returns, so a row stuck here
            because our activation step failed is the most expensive kind to treat as free.
    """

    scanned: int
    failed: int
    suspended: int
    active: int
    pending: int

    def to_dict(self) -> dict[str, Any]:
        scanned = self.scanned

        failed = self.failed

        suspended = self.suspended

        active = self.active

        pending = self.pending

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "scanned": scanned,
                "failed": failed,
                "suspended": suspended,
                "active": active,
                "pending": pending,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        scanned = d.pop("scanned")

        failed = d.pop("failed")

        suspended = d.pop("suspended")

        active = d.pop("active")

        pending = d.pop("pending")

        admin_panel_licence_summary = cls(
            scanned=scanned,
            failed=failed,
            suspended=suspended,
            active=active,
            pending=pending,
        )

        return admin_panel_licence_summary
