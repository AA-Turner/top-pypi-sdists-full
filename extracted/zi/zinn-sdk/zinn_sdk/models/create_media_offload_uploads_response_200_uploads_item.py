from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CreateMediaOffloadUploadsResponse200UploadsItem")


@_attrs_define
class CreateMediaOffloadUploadsResponse200UploadsItem:
    """
    Attributes:
        key (str):
        url (str):
        expires_at (datetime.datetime):
        public_url (str): Where the object will be readable, or empty for a private bucket.
    """

    key: str
    url: str
    expires_at: datetime.datetime
    public_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        url = self.url

        expires_at = self.expires_at.isoformat()

        public_url = self.public_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "url": url,
                "expires_at": expires_at,
                "public_url": public_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        url = d.pop("url")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        public_url = d.pop("public_url")

        create_media_offload_uploads_response_200_uploads_item = cls(
            key=key,
            url=url,
            expires_at=expires_at,
            public_url=public_url,
        )

        create_media_offload_uploads_response_200_uploads_item.additional_properties = d
        return create_media_offload_uploads_response_200_uploads_item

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
