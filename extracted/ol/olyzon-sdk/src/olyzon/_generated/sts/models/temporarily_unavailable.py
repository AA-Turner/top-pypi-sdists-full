from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.temporarily_unavailable_error import TemporarilyUnavailableError
from ..types import UNSET, Unset

T = TypeVar("T", bound="TemporarilyUnavailable")


@_attrs_define
class TemporarilyUnavailable:
    """Clerk cannot be reached: retry later.

    Attributes:
        error (TemporarilyUnavailableError): Machine-readable error code.
        error_description (str): What went wrong, for people. Never contains internal details.
    """

    error: TemporarilyUnavailableError
    error_description: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        error = self.error.value

        error_description = self.error_description

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "error": error,
                "error_description": error_description,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        error = TemporarilyUnavailableError(d.pop("error"))

        error_description = d.pop("error_description")

        temporarily_unavailable = cls(
            error=error,
            error_description=error_description,
        )

        temporarily_unavailable.additional_properties = d
        return temporarily_unavailable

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
