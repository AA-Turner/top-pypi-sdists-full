from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_free_credit_count import AdminFreeCreditCount


T = TypeVar("T", bound="AdminFreeCreditPeriods")


@_attrs_define
class AdminFreeCreditPeriods:
    """
    Attributes:
        today (AdminFreeCreditCount):
        field_7d (AdminFreeCreditCount):
        field_30d (AdminFreeCreditCount):
        all_ (AdminFreeCreditCount):
    """

    today: AdminFreeCreditCount
    field_7d: AdminFreeCreditCount
    field_30d: AdminFreeCreditCount
    all_: AdminFreeCreditCount
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        today = self.today.to_dict()

        field_7d = self.field_7d.to_dict()

        field_30d = self.field_30d.to_dict()

        all_ = self.all_.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "today": today,
                "7d": field_7d,
                "30d": field_30d,
                "all": all_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_free_credit_count import AdminFreeCreditCount  # noqa: PLC0415

        d = dict(src_dict)
        today = AdminFreeCreditCount.from_dict(d.pop("today"))

        field_7d = AdminFreeCreditCount.from_dict(d.pop("7d"))

        field_30d = AdminFreeCreditCount.from_dict(d.pop("30d"))

        all_ = AdminFreeCreditCount.from_dict(d.pop("all"))

        admin_free_credit_periods = cls(
            today=today,
            field_7d=field_7d,
            field_30d=field_30d,
            all_=all_,
        )

        admin_free_credit_periods.additional_properties = d
        return admin_free_credit_periods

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
