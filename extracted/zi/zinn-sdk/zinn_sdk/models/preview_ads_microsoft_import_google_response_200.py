from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.preview_ads_microsoft_import_google_response_200_data_item import (
        PreviewAdsMicrosoftImportGoogleResponse200DataItem,
    )


T = TypeVar("T", bound="PreviewAdsMicrosoftImportGoogleResponse200")


@_attrs_define
class PreviewAdsMicrosoftImportGoogleResponse200:
    """
    Attributes:
        connection_id (UUID):
        google_connection_id (UUID):
        currency (str):
        data (list[PreviewAdsMicrosoftImportGoogleResponse200DataItem]):
    """

    connection_id: UUID
    google_connection_id: UUID
    currency: str
    data: list[PreviewAdsMicrosoftImportGoogleResponse200DataItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        google_connection_id = str(self.google_connection_id)

        currency = self.currency

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "google_connection_id": google_connection_id,
                "currency": currency,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.preview_ads_microsoft_import_google_response_200_data_item import (
            PreviewAdsMicrosoftImportGoogleResponse200DataItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        google_connection_id = UUID(d.pop("google_connection_id"))

        currency = d.pop("currency")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = PreviewAdsMicrosoftImportGoogleResponse200DataItem.from_dict(data_item_data)

            data.append(data_item)

        preview_ads_microsoft_import_google_response_200 = cls(
            connection_id=connection_id,
            google_connection_id=google_connection_id,
            currency=currency,
            data=data,
        )

        preview_ads_microsoft_import_google_response_200.additional_properties = d
        return preview_ads_microsoft_import_google_response_200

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
