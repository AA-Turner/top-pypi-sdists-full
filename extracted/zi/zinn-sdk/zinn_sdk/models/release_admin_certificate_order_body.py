from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.release_admin_certificate_order_body_outcome import ReleaseAdminCertificateOrderBodyOutcome
from ..types import UNSET, Unset

T = TypeVar("T", bound="ReleaseAdminCertificateOrderBody")


@_attrs_define
class ReleaseAdminCertificateOrderBody:
    """
    Attributes:
        outcome (ReleaseAdminCertificateOrderBodyOutcome):
        vendor_ref (str | Unset): The authority's order reference; required for `attach`.
    """

    outcome: ReleaseAdminCertificateOrderBodyOutcome
    vendor_ref: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome.value

        vendor_ref = self.vendor_ref

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "outcome": outcome,
            }
        )
        if vendor_ref is not UNSET:
            field_dict["vendor_ref"] = vendor_ref

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        outcome = ReleaseAdminCertificateOrderBodyOutcome(d.pop("outcome"))

        vendor_ref = d.pop("vendor_ref", UNSET)

        release_admin_certificate_order_body = cls(
            outcome=outcome,
            vendor_ref=vendor_ref,
        )

        return release_admin_certificate_order_body
