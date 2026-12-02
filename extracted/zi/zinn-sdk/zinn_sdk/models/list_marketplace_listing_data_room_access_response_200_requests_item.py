from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_marketplace_listing_data_room_access_response_200_requests_item_state import (
    ListMarketplaceListingDataRoomAccessResponse200RequestsItemState,
)

T = TypeVar("T", bound="ListMarketplaceListingDataRoomAccessResponse200RequestsItem")


@_attrs_define
class ListMarketplaceListingDataRoomAccessResponse200RequestsItem:
    """
    Attributes:
        id (UUID):
        buyer_org_id (UUID):
        buyer_org_name (str):
        state (ListMarketplaceListingDataRoomAccessResponse200RequestsItemState):
        message (str):
        requested_by (str):
        created_at (datetime.datetime):
        decided_at (datetime.datetime | None):
        buyer_missing (list[str]):
    """

    id: UUID
    buyer_org_id: UUID
    buyer_org_name: str
    state: ListMarketplaceListingDataRoomAccessResponse200RequestsItemState
    message: str
    requested_by: str
    created_at: datetime.datetime
    decided_at: datetime.datetime | None
    buyer_missing: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        buyer_org_id = str(self.buyer_org_id)

        buyer_org_name = self.buyer_org_name

        state = self.state.value

        message = self.message

        requested_by = self.requested_by

        created_at = self.created_at.isoformat()

        decided_at: None | str
        if isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        buyer_missing = self.buyer_missing

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "buyer_org_id": buyer_org_id,
                "buyer_org_name": buyer_org_name,
                "state": state,
                "message": message,
                "requested_by": requested_by,
                "created_at": created_at,
                "decided_at": decided_at,
                "buyer_missing": buyer_missing,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        buyer_org_id = UUID(d.pop("buyer_org_id"))

        buyer_org_name = d.pop("buyer_org_name")

        state = ListMarketplaceListingDataRoomAccessResponse200RequestsItemState(d.pop("state"))

        message = d.pop("message")

        requested_by = d.pop("requested_by")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_decided_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        decided_at = _parse_decided_at(d.pop("decided_at"))

        buyer_missing = cast(list[str], d.pop("buyer_missing"))

        list_marketplace_listing_data_room_access_response_200_requests_item = cls(
            id=id,
            buyer_org_id=buyer_org_id,
            buyer_org_name=buyer_org_name,
            state=state,
            message=message,
            requested_by=requested_by,
            created_at=created_at,
            decided_at=decided_at,
            buyer_missing=buyer_missing,
        )

        list_marketplace_listing_data_room_access_response_200_requests_item.additional_properties = d
        return list_marketplace_listing_data_room_access_response_200_requests_item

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
