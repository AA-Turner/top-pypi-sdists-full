from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_compute_trust_waiver import AdminComputeTrustWaiver


T = TypeVar("T", bound="AdminComputeTrustWaiverEnvelope")


@_attrs_define
class AdminComputeTrustWaiverEnvelope:
    """
    Attributes:
        data (AdminComputeTrustWaiver):
    """

    data: AdminComputeTrustWaiver

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_compute_trust_waiver import AdminComputeTrustWaiver  # noqa: PLC0415

        d = dict(src_dict)
        data = AdminComputeTrustWaiver.from_dict(d.pop("data"))

        admin_compute_trust_waiver_envelope = cls(
            data=data,
        )

        return admin_compute_trust_waiver_envelope
