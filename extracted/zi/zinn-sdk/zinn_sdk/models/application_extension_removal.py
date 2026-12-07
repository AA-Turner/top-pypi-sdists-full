from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ApplicationExtensionRemoval")


@_attrs_define
class ApplicationExtensionRemoval:
    """
    Attributes:
        application (str):
        extension_id (str):
        removed (bool):
        restore_point (None | str):
        exit_code (int):
    """

    application: str
    extension_id: str
    removed: bool
    restore_point: None | str
    exit_code: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        application = self.application

        extension_id = self.extension_id

        removed = self.removed

        restore_point: None | str
        restore_point = self.restore_point

        exit_code = self.exit_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "application": application,
                "extension_id": extension_id,
                "removed": removed,
                "restore_point": restore_point,
                "exit_code": exit_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        application = d.pop("application")

        extension_id = d.pop("extension_id")

        removed = d.pop("removed")

        def _parse_restore_point(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        restore_point = _parse_restore_point(d.pop("restore_point"))

        exit_code = d.pop("exit_code")

        application_extension_removal = cls(
            application=application,
            extension_id=extension_id,
            removed=removed,
            restore_point=restore_point,
            exit_code=exit_code,
        )

        application_extension_removal.additional_properties = d
        return application_extension_removal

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
