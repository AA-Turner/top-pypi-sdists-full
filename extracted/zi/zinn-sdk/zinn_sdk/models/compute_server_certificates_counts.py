from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerCertificatesCounts")


@_attrs_define
class ComputeServerCertificatesCounts:
    """
    Attributes:
        total (int):
        serving (int):
        expiring_soon (int):
        problem (int): Sites whose certificate failed or was never attempted.
    """

    total: int
    serving: int
    expiring_soon: int
    problem: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        serving = self.serving

        expiring_soon = self.expiring_soon

        problem = self.problem

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "serving": serving,
                "expiring_soon": expiring_soon,
                "problem": problem,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        total = d.pop("total")

        serving = d.pop("serving")

        expiring_soon = d.pop("expiring_soon")

        problem = d.pop("problem")

        compute_server_certificates_counts = cls(
            total=total,
            serving=serving,
            expiring_soon=expiring_soon,
            problem=problem,
        )

        compute_server_certificates_counts.additional_properties = d
        return compute_server_certificates_counts

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
