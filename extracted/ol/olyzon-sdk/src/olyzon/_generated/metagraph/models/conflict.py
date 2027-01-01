from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.conflict_error import ConflictError
from ..types import UNSET, Unset

T = TypeVar("T", bound="Conflict")


@_attrs_define
class Conflict:
    """The request conflicts with what the workspace holds; `workspace_not_provisioned`
    when it needs the base design, which shady-provisioning has not written in
    the workspace yet (its entity `project`).

        Attributes:
            error (ConflictError): Machine-readable error code.
            error_description (str): What went wrong, for people. Never contains internal details.
    """

    error: ConflictError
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
        error = ConflictError(d.pop("error"))

        error_description = d.pop("error_description")

        conflict = cls(
            error=error,
            error_description=error_description,
        )

        conflict.additional_properties = d
        return conflict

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
