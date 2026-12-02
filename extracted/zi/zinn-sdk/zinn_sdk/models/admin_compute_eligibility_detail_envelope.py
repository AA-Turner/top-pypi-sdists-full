from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_compute_eligibility_detail_envelope_data import AdminComputeEligibilityDetailEnvelopeData


T = TypeVar("T", bound="AdminComputeEligibilityDetailEnvelope")


@_attrs_define
class AdminComputeEligibilityDetailEnvelope:
    """
    Attributes:
        data (AdminComputeEligibilityDetailEnvelopeData):
    """

    data: AdminComputeEligibilityDetailEnvelopeData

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
        from ..models.admin_compute_eligibility_detail_envelope_data import AdminComputeEligibilityDetailEnvelopeData  # noqa: PLC0415

        d = dict(src_dict)
        data = AdminComputeEligibilityDetailEnvelopeData.from_dict(d.pop("data"))

        admin_compute_eligibility_detail_envelope = cls(
            data=data,
        )

        return admin_compute_eligibility_detail_envelope
