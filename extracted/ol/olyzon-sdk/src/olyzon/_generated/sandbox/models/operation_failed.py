from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.operation_error_code import OperationErrorCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="OperationFailed")


@_attrs_define
class OperationFailed:
    """An operation that failed: a result for its caller to act on, not an error of the API.

    Attributes:
        ok (bool):
        error (OperationErrorCode): Why an operation could not be done as asked.
        message (str):
    """

    ok: bool
    error: OperationErrorCode
    message: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        error = self.error.value

        message = self.message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ok": ok,
                "error": error,
                "message": message,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ok = d.pop("ok")

        error = OperationErrorCode(d.pop("error"))

        message = d.pop("message")

        operation_failed = cls(
            ok=ok,
            error=error,
            message=message,
        )

        operation_failed.additional_properties = d
        return operation_failed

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
