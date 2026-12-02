from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.create_media_offload_uploads_response_200_uploads_item import (
        CreateMediaOffloadUploadsResponse200UploadsItem,
    )


T = TypeVar("T", bound="CreateMediaOffloadUploadsResponse200")


@_attrs_define
class CreateMediaOffloadUploadsResponse200:
    """
    Attributes:
        uploads (list[CreateMediaOffloadUploadsResponse200UploadsItem]):
    """

    uploads: list[CreateMediaOffloadUploadsResponse200UploadsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        uploads = []
        for uploads_item_data in self.uploads:
            uploads_item = uploads_item_data.to_dict()
            uploads.append(uploads_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "uploads": uploads,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.create_media_offload_uploads_response_200_uploads_item import (
            CreateMediaOffloadUploadsResponse200UploadsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        uploads = []
        _uploads = d.pop("uploads")
        for uploads_item_data in _uploads:
            uploads_item = CreateMediaOffloadUploadsResponse200UploadsItem.from_dict(uploads_item_data)

            uploads.append(uploads_item)

        create_media_offload_uploads_response_200 = cls(
            uploads=uploads,
        )

        create_media_offload_uploads_response_200.additional_properties = d
        return create_media_offload_uploads_response_200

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
