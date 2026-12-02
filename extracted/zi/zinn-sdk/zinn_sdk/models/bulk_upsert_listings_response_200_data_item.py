from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.bulk_upsert_listings_response_200_data_item_status import BulkUpsertListingsResponse200DataItemStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="BulkUpsertListingsResponse200DataItem")


@_attrs_define
class BulkUpsertListingsResponse200DataItem:
    """
    Attributes:
        line (int):
        status (BulkUpsertListingsResponse200DataItemStatus):
        listing_id (str | Unset):
        state (str | Unset):
        error (str | Unset):
    """

    line: int
    status: BulkUpsertListingsResponse200DataItemStatus
    listing_id: str | Unset = UNSET
    state: str | Unset = UNSET
    error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        line = self.line

        status = self.status.value

        listing_id = self.listing_id

        state = self.state

        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "line": line,
                "status": status,
            }
        )
        if listing_id is not UNSET:
            field_dict["listing_id"] = listing_id
        if state is not UNSET:
            field_dict["state"] = state
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        line = d.pop("line")

        status = BulkUpsertListingsResponse200DataItemStatus(d.pop("status"))

        listing_id = d.pop("listing_id", UNSET)

        state = d.pop("state", UNSET)

        error = d.pop("error", UNSET)

        bulk_upsert_listings_response_200_data_item = cls(
            line=line,
            status=status,
            listing_id=listing_id,
            state=state,
            error=error,
        )

        bulk_upsert_listings_response_200_data_item.additional_properties = d
        return bulk_upsert_listings_response_200_data_item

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
