from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.precondition_failed_error import PreconditionFailedError
from ..types import UNSET, Unset

T = TypeVar("T", bound="PreconditionFailed")


@_attrs_define
class PreconditionFailed:
    """A precondition the request sent no longer holds: `precondition_failed`
    for `If-Match` (the resource has another version), `schema_changed` for
    `If-Schema-Match` (the entity's schema has another version).

        Attributes:
            error (PreconditionFailedError): Machine-readable error code.
            error_description (str): What went wrong, for people. Never contains internal details.
    """

    error: PreconditionFailedError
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
        error = PreconditionFailedError(d.pop("error"))

        error_description = d.pop("error_description")

        precondition_failed = cls(
            error=error,
            error_description=error_description,
        )

        precondition_failed.additional_properties = d
        return precondition_failed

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
