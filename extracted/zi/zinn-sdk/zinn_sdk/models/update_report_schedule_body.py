from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.update_report_schedule_body_cadence import UpdateReportScheduleBodyCadence

T = TypeVar("T", bound="UpdateReportScheduleBody")


@_attrs_define
class UpdateReportScheduleBody:
    """
    Attributes:
        cadence (UpdateReportScheduleBodyCadence):
    """

    cadence: UpdateReportScheduleBodyCadence
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cadence = self.cadence.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "cadence": cadence,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cadence = UpdateReportScheduleBodyCadence(d.pop("cadence"))

        update_report_schedule_body = cls(
            cadence=cadence,
        )

        update_report_schedule_body.additional_properties = d
        return update_report_schedule_body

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
