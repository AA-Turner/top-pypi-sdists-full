from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.report_schedule_create_cadence import ReportScheduleCreateCadence
from ..types import UNSET, Unset

T = TypeVar("T", bound="ReportScheduleCreate")


@_attrs_define
class ReportScheduleCreate:
    """
    Attributes:
        email (str):
        cadence (ReportScheduleCreateCadence):
        locale (str | Unset):
    """

    email: str
    cadence: ReportScheduleCreateCadence
    locale: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        cadence = self.cadence.value

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "cadence": cadence,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        cadence = ReportScheduleCreateCadence(d.pop("cadence"))

        locale = d.pop("locale", UNSET)

        report_schedule_create = cls(
            email=email,
            cadence=cadence,
            locale=locale,
        )

        report_schedule_create.additional_properties = d
        return report_schedule_create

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
