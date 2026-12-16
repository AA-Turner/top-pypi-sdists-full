from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.threads_deletion_status_response_200_status import ThreadsDeletionStatusResponse200Status

T = TypeVar("T", bound="ThreadsDeletionStatusResponse200")


@_attrs_define
class ThreadsDeletionStatusResponse200:
    """
    Attributes:
        confirmation_code (str):
        status (ThreadsDeletionStatusResponse200Status):
        detail (str):
    """

    confirmation_code: str
    status: ThreadsDeletionStatusResponse200Status
    detail: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        confirmation_code = self.confirmation_code

        status = self.status.value

        detail = self.detail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "confirmation_code": confirmation_code,
                "status": status,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        confirmation_code = d.pop("confirmation_code")

        status = ThreadsDeletionStatusResponse200Status(d.pop("status"))

        detail = d.pop("detail")

        threads_deletion_status_response_200 = cls(
            confirmation_code=confirmation_code,
            status=status,
            detail=detail,
        )

        threads_deletion_status_response_200.additional_properties = d
        return threads_deletion_status_response_200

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
