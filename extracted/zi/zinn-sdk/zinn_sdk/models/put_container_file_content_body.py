from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.put_container_file_content_body_encoding import PutContainerFileContentBodyEncoding
from ..types import UNSET, Unset

T = TypeVar("T", bound="PutContainerFileContentBody")


@_attrs_define
class PutContainerFileContentBody:
    """
    Attributes:
        path (str):
        content (str):
        encoding (PutContainerFileContentBodyEncoding | Unset):  Default: PutContainerFileContentBodyEncoding.UTF_8.
        create (bool | Unset):  Default: False.
    """

    path: str
    content: str
    encoding: PutContainerFileContentBodyEncoding | Unset = PutContainerFileContentBodyEncoding.UTF_8
    create: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        content = self.content

        encoding: str | Unset = UNSET
        if not isinstance(self.encoding, Unset):
            encoding = self.encoding.value

        create = self.create

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "path": path,
                "content": content,
            }
        )
        if encoding is not UNSET:
            field_dict["encoding"] = encoding
        if create is not UNSET:
            field_dict["create"] = create

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        content = d.pop("content")

        _encoding = d.pop("encoding", UNSET)
        encoding: PutContainerFileContentBodyEncoding | Unset
        if isinstance(_encoding, Unset):
            encoding = UNSET
        else:
            encoding = PutContainerFileContentBodyEncoding(_encoding)

        create = d.pop("create", UNSET)

        put_container_file_content_body = cls(
            path=path,
            content=content,
            encoding=encoding,
            create=create,
        )

        put_container_file_content_body.additional_properties = d
        return put_container_file_content_body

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
