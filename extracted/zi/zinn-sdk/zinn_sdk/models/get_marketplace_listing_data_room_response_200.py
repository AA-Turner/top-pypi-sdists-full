from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_marketplace_listing_data_room_response_200_access_state_type_1 import (
    GetMarketplaceListingDataRoomResponse200AccessStateType1,
)
from ..models.get_marketplace_listing_data_room_response_200_access_state_type_2_type_1 import (
    GetMarketplaceListingDataRoomResponse200AccessStateType2Type1,
)
from ..models.get_marketplace_listing_data_room_response_200_access_state_type_3_type_1 import (
    GetMarketplaceListingDataRoomResponse200AccessStateType3Type1,
)

if TYPE_CHECKING:
    from ..models.marketplace_data_room_document import MarketplaceDataRoomDocument


T = TypeVar("T", bound="GetMarketplaceListingDataRoomResponse200")


@_attrs_define
class GetMarketplaceListingDataRoomResponse200:
    """
    Attributes:
        org_id (UUID):
        open_ (bool):
        missing (list[str]):
        access_state (GetMarketplaceListingDataRoomResponse200AccessStateType1 |
            GetMarketplaceListingDataRoomResponse200AccessStateType2Type1 |
            GetMarketplaceListingDataRoomResponse200AccessStateType3Type1 | None):
        checks_required (bool):
        documents (list[MarketplaceDataRoomDocument]):
    """

    org_id: UUID
    open_: bool
    missing: list[str]
    access_state: (
        GetMarketplaceListingDataRoomResponse200AccessStateType1
        | GetMarketplaceListingDataRoomResponse200AccessStateType2Type1
        | GetMarketplaceListingDataRoomResponse200AccessStateType3Type1
        | None
    )
    checks_required: bool
    documents: list[MarketplaceDataRoomDocument]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        open_ = self.open_

        missing = self.missing

        access_state: None | str
        if isinstance(self.access_state, GetMarketplaceListingDataRoomResponse200AccessStateType1):
            access_state = self.access_state.value
        elif isinstance(self.access_state, GetMarketplaceListingDataRoomResponse200AccessStateType2Type1):
            access_state = self.access_state.value
        elif isinstance(self.access_state, GetMarketplaceListingDataRoomResponse200AccessStateType3Type1):
            access_state = self.access_state.value
        else:
            access_state = self.access_state

        checks_required = self.checks_required

        documents = []
        for documents_item_data in self.documents:
            documents_item = documents_item_data.to_dict()
            documents.append(documents_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "open": open_,
                "missing": missing,
                "access_state": access_state,
                "checks_required": checks_required,
                "documents": documents,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_data_room_document import MarketplaceDataRoomDocument  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        open_ = d.pop("open")

        missing = cast(list[str], d.pop("missing"))

        def _parse_access_state(
            data: object,
        ) -> (
            GetMarketplaceListingDataRoomResponse200AccessStateType1
            | GetMarketplaceListingDataRoomResponse200AccessStateType2Type1
            | GetMarketplaceListingDataRoomResponse200AccessStateType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                access_state_type_1 = GetMarketplaceListingDataRoomResponse200AccessStateType1(data)

                return access_state_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                access_state_type_2_type_1 = GetMarketplaceListingDataRoomResponse200AccessStateType2Type1(data)

                return access_state_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                access_state_type_3_type_1 = GetMarketplaceListingDataRoomResponse200AccessStateType3Type1(data)

                return access_state_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                GetMarketplaceListingDataRoomResponse200AccessStateType1
                | GetMarketplaceListingDataRoomResponse200AccessStateType2Type1
                | GetMarketplaceListingDataRoomResponse200AccessStateType3Type1
                | None,
                data,
            )

        access_state = _parse_access_state(d.pop("access_state"))

        checks_required = d.pop("checks_required")

        documents = []
        _documents = d.pop("documents")
        for documents_item_data in _documents:
            documents_item = MarketplaceDataRoomDocument.from_dict(documents_item_data)

            documents.append(documents_item)

        get_marketplace_listing_data_room_response_200 = cls(
            org_id=org_id,
            open_=open_,
            missing=missing,
            access_state=access_state,
            checks_required=checks_required,
            documents=documents,
        )

        get_marketplace_listing_data_room_response_200.additional_properties = d
        return get_marketplace_listing_data_room_response_200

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
