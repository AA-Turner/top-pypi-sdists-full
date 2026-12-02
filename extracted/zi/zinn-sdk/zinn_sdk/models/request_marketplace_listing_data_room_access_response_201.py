from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.request_marketplace_listing_data_room_access_response_201_state import (
    RequestMarketplaceListingDataRoomAccessResponse201State,
)

T = TypeVar("T", bound="RequestMarketplaceListingDataRoomAccessResponse201")


@_attrs_define
class RequestMarketplaceListingDataRoomAccessResponse201:
    """
    Attributes:
        id (UUID):
        state (RequestMarketplaceListingDataRoomAccessResponse201State):
    """

    id: UUID
    state: RequestMarketplaceListingDataRoomAccessResponse201State
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        state = self.state.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "state": state,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        state = RequestMarketplaceListingDataRoomAccessResponse201State(d.pop("state"))

        request_marketplace_listing_data_room_access_response_201 = cls(
            id=id,
            state=state,
        )

        request_marketplace_listing_data_room_access_response_201.additional_properties = d
        return request_marketplace_listing_data_room_access_response_201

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
