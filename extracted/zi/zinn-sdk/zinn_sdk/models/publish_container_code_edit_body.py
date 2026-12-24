from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PublishContainerCodeEditBody")


@_attrs_define
class PublishContainerCodeEditBody:
    """
    Attributes:
        path (str):
        content (str):
        sha (str | Unset): The sha the editor opened; empty for a new file.
        message (str | Unset):
    """

    path: str
    content: str
    sha: str | Unset = UNSET
    message: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        content = self.content

        sha = self.sha

        message = self.message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "path": path,
                "content": content,
            }
        )
        if sha is not UNSET:
            field_dict["sha"] = sha
        if message is not UNSET:
            field_dict["message"] = message

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        content = d.pop("content")

        sha = d.pop("sha", UNSET)

        message = d.pop("message", UNSET)

        publish_container_code_edit_body = cls(
            path=path,
            content=content,
            sha=sha,
            message=message,
        )

        publish_container_code_edit_body.additional_properties = d
        return publish_container_code_edit_body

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
