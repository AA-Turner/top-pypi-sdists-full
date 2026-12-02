from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_lifecycle_sequence_enrollments_exited import AdminLifecycleSequenceEnrollmentsExited


T = TypeVar("T", bound="AdminLifecycleSequenceEnrollments")


@_attrs_define
class AdminLifecycleSequenceEnrollments:
    """
    Attributes:
        total (int):
        active (int):
        exited (AdminLifecycleSequenceEnrollmentsExited): Exits by reason; every reason is present.
    """

    total: int
    active: int
    exited: AdminLifecycleSequenceEnrollmentsExited
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        active = self.active

        exited = self.exited.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "active": active,
                "exited": exited,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_lifecycle_sequence_enrollments_exited import AdminLifecycleSequenceEnrollmentsExited  # noqa: PLC0415

        d = dict(src_dict)
        total = d.pop("total")

        active = d.pop("active")

        exited = AdminLifecycleSequenceEnrollmentsExited.from_dict(d.pop("exited"))

        admin_lifecycle_sequence_enrollments = cls(
            total=total,
            active=active,
            exited=exited,
        )

        admin_lifecycle_sequence_enrollments.additional_properties = d
        return admin_lifecycle_sequence_enrollments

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
