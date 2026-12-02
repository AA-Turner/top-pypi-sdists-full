from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminCertificateOrderSummary")


@_attrs_define
class AdminCertificateOrderSummary:
    """
    Attributes:
        scanned (int): ⛔⛔ Rows the query actually returned. Read this before the counts below.
        awaiting_validation (int): ⛔⛔ **Paid and not issued.** Nothing in the platform moves this state — only the
            customer acting on the authority's instructions does — so an order sits here indefinitely with nothing on our
            side looking wrong.
        held (int): ⛔⛔ **Paid and held for staff**: the authority did not confirm the purchase, or the account lapsed
            before it. One staff alert each; release with `releaseAdminCertificateOrder`.
        issued (int):
        failed (int):
        expired (int):
    """

    scanned: int
    awaiting_validation: int
    held: int
    issued: int
    failed: int
    expired: int

    def to_dict(self) -> dict[str, Any]:
        scanned = self.scanned

        awaiting_validation = self.awaiting_validation

        held = self.held

        issued = self.issued

        failed = self.failed

        expired = self.expired

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "scanned": scanned,
                "awaiting_validation": awaiting_validation,
                "held": held,
                "issued": issued,
                "failed": failed,
                "expired": expired,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        scanned = d.pop("scanned")

        awaiting_validation = d.pop("awaiting_validation")

        held = d.pop("held")

        issued = d.pop("issued")

        failed = d.pop("failed")

        expired = d.pop("expired")

        admin_certificate_order_summary = cls(
            scanned=scanned,
            awaiting_validation=awaiting_validation,
            held=held,
            issued=issued,
            failed=failed,
            expired=expired,
        )

        return admin_certificate_order_summary
