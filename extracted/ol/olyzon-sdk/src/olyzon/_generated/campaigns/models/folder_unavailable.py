from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.folder_unavailable_error import FolderUnavailableError
from ..types import UNSET, Unset

T = TypeVar("T", bound="FolderUnavailable")


@_attrs_define
class FolderUnavailable:
    """A campaign created whose folder was not: the sandbox did not answer.
    `PUT /v1/campaigns/{id}/folder` writes it again.

        Attributes:
            error (FolderUnavailableError):
            error_description (str): Names the campaign created, and the route that writes its folder again.
    """

    error: FolderUnavailableError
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
        error = FolderUnavailableError(d.pop("error"))

        error_description = d.pop("error_description")

        folder_unavailable = cls(
            error=error,
            error_description=error_description,
        )

        folder_unavailable.additional_properties = d
        return folder_unavailable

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
