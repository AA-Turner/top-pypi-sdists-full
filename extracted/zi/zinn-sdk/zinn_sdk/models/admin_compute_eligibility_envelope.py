from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_compute_eligibility import AdminComputeEligibility


T = TypeVar("T", bound="AdminComputeEligibilityEnvelope")


@_attrs_define
class AdminComputeEligibilityEnvelope:
    """
    Attributes:
        data (AdminComputeEligibility): One organisation's verification file, as the staff queue renders it.
    """

    data: AdminComputeEligibility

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
        from ..models.admin_compute_eligibility import AdminComputeEligibility  # noqa: PLC0415

        d = dict(src_dict)
        data = AdminComputeEligibility.from_dict(d.pop("data"))

        admin_compute_eligibility_envelope = cls(
            data=data,
        )

        return admin_compute_eligibility_envelope
