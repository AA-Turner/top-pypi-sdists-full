from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.platform_error_status_input_status import PlatformErrorStatusInputStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="PlatformErrorStatusInput")


@_attrs_define
class PlatformErrorStatusInput:
    """
    Attributes:
        status (PlatformErrorStatusInputStatus):
        note (str | Unset): One operator writing to another. Deliberately not translated — it is left in whatever
            language it was written in.
    """

    status: PlatformErrorStatusInputStatus
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = PlatformErrorStatusInputStatus(d.pop("status"))

        note = d.pop("note", UNSET)

        platform_error_status_input = cls(
            status=status,
            note=note,
        )

        platform_error_status_input.additional_properties = d
        return platform_error_status_input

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
