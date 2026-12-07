from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.listing_sync_write_result_buy import ListingSyncWriteResultBuy
from ..models.listing_sync_write_result_held import ListingSyncWriteResultHeld
from ..models.listing_sync_write_result_reason import ListingSyncWriteResultReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="ListingSyncWriteResult")


@_attrs_define
class ListingSyncWriteResult:
    """The answer to a signed upsert or withdraw of a partner listing mirror.

    Attributes:
        applied (bool):
        reason (ListingSyncWriteResultReason | Unset):
        stored_version (int | Unset):
        id (str | Unset):
        origin_version (int | Unset):
        review_state (str | Unset):
        held (ListingSyncWriteResultHeld | Unset): R13 hold: non-empty when the mirror duplicates one of our live
            listings and was hidden for staff.
        status (str | Unset):
        noindex (bool | Unset):
        buy (ListingSyncWriteResultBuy | Unset):
    """

    applied: bool
    reason: ListingSyncWriteResultReason | Unset = UNSET
    stored_version: int | Unset = UNSET
    id: str | Unset = UNSET
    origin_version: int | Unset = UNSET
    review_state: str | Unset = UNSET
    held: ListingSyncWriteResultHeld | Unset = UNSET
    status: str | Unset = UNSET
    noindex: bool | Unset = UNSET
    buy: ListingSyncWriteResultBuy | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        applied = self.applied

        reason: str | Unset = UNSET
        if not isinstance(self.reason, Unset):
            reason = self.reason.value

        stored_version = self.stored_version

        id = self.id

        origin_version = self.origin_version

        review_state = self.review_state

        held: str | Unset = UNSET
        if not isinstance(self.held, Unset):
            held = self.held.value

        status = self.status

        noindex = self.noindex

        buy: str | Unset = UNSET
        if not isinstance(self.buy, Unset):
            buy = self.buy.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "applied": applied,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if stored_version is not UNSET:
            field_dict["stored_version"] = stored_version
        if id is not UNSET:
            field_dict["id"] = id
        if origin_version is not UNSET:
            field_dict["origin_version"] = origin_version
        if review_state is not UNSET:
            field_dict["review_state"] = review_state
        if held is not UNSET:
            field_dict["held"] = held
        if status is not UNSET:
            field_dict["status"] = status
        if noindex is not UNSET:
            field_dict["noindex"] = noindex
        if buy is not UNSET:
            field_dict["buy"] = buy

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        applied = d.pop("applied")

        _reason = d.pop("reason", UNSET)
        reason: ListingSyncWriteResultReason | Unset
        if isinstance(_reason, Unset):
            reason = UNSET
        else:
            reason = ListingSyncWriteResultReason(_reason)

        stored_version = d.pop("stored_version", UNSET)

        id = d.pop("id", UNSET)

        origin_version = d.pop("origin_version", UNSET)

        review_state = d.pop("review_state", UNSET)

        _held = d.pop("held", UNSET)
        held: ListingSyncWriteResultHeld | Unset
        if isinstance(_held, Unset):
            held = UNSET
        else:
            held = ListingSyncWriteResultHeld(_held)

        status = d.pop("status", UNSET)

        noindex = d.pop("noindex", UNSET)

        _buy = d.pop("buy", UNSET)
        buy: ListingSyncWriteResultBuy | Unset
        if isinstance(_buy, Unset):
            buy = UNSET
        else:
            buy = ListingSyncWriteResultBuy(_buy)

        listing_sync_write_result = cls(
            applied=applied,
            reason=reason,
            stored_version=stored_version,
            id=id,
            origin_version=origin_version,
            review_state=review_state,
            held=held,
            status=status,
            noindex=noindex,
            buy=buy,
        )

        listing_sync_write_result.additional_properties = d
        return listing_sync_write_result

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
