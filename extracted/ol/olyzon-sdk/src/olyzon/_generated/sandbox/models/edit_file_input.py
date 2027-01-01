from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EditFileInput")


@_attrs_define
class EditFileInput:
    """Replaces text in a file.

    Attributes:
        path (str): A path relative to `/mnt`, where the jail holds the resources (`root/campaigns/c1/brief.md`) the
            session's own folder (`session/notes.md`) and its attachments, read-only (`attachments/<id>/brief.pdf`): one
            that leads outside them is refused (`outside_resources`).
        old_string (str):
        new_string (str):
        replace_all (bool | Unset): Every occurrence; without it, `oldString` must occur once (`ambiguous_edit`).
            Default `false`.
    """

    path: str
    old_string: str
    new_string: str
    replace_all: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        old_string = self.old_string

        new_string = self.new_string

        replace_all = self.replace_all

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "path": path,
                "oldString": old_string,
                "newString": new_string,
            }
        )
        if replace_all is not UNSET:
            field_dict["replaceAll"] = replace_all

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        old_string = d.pop("oldString")

        new_string = d.pop("newString")

        replace_all = d.pop("replaceAll", UNSET)

        edit_file_input = cls(
            path=path,
            old_string=old_string,
            new_string=new_string,
            replace_all=replace_all,
        )

        edit_file_input.additional_properties = d
        return edit_file_input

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
