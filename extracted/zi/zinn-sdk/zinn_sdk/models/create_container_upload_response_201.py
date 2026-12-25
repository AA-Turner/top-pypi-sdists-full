from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.create_container_upload_response_201_headers import CreateContainerUploadResponse201Headers


T = TypeVar("T", bound="CreateContainerUploadResponse201")


@_attrs_define
class CreateContainerUploadResponse201:
    """
    Attributes:
        upload_id (UUID):
        upload_url (str):
        method (str):
        headers (CreateContainerUploadResponse201Headers):
        expires_at (str):
        max_bytes (int):
    """

    upload_id: UUID
    upload_url: str
    method: str
    headers: CreateContainerUploadResponse201Headers
    expires_at: str
    max_bytes: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        upload_id = str(self.upload_id)

        upload_url = self.upload_url

        method = self.method

        headers = self.headers.to_dict()

        expires_at = self.expires_at

        max_bytes = self.max_bytes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "upload_id": upload_id,
                "upload_url": upload_url,
                "method": method,
                "headers": headers,
                "expires_at": expires_at,
                "max_bytes": max_bytes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.create_container_upload_response_201_headers import CreateContainerUploadResponse201Headers  # noqa: PLC0415

        d = dict(src_dict)
        upload_id = UUID(d.pop("upload_id"))

        upload_url = d.pop("upload_url")

        method = d.pop("method")

        headers = CreateContainerUploadResponse201Headers.from_dict(d.pop("headers"))

        expires_at = d.pop("expires_at")

        max_bytes = d.pop("max_bytes")

        create_container_upload_response_201 = cls(
            upload_id=upload_id,
            upload_url=upload_url,
            method=method,
            headers=headers,
            expires_at=expires_at,
            max_bytes=max_bytes,
        )

        create_container_upload_response_201.additional_properties = d
        return create_container_upload_response_201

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
