from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceDisputeDetailHandoverItemsItem")


@_attrs_define
class MarketplaceDisputeDetailHandoverItemsItem:
    """
    Attributes:
        id (UUID | Unset):
        label (str | Unset):
        required (bool | Unset):
        state (str | Unset):
        seller_note (str | Unset):
        buyer_note (str | Unset):
        flagged_reason (str | Unset):
    """

    id: UUID | Unset = UNSET
    label: str | Unset = UNSET
    required: bool | Unset = UNSET
    state: str | Unset = UNSET
    seller_note: str | Unset = UNSET
    buyer_note: str | Unset = UNSET
    flagged_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        label = self.label

        required = self.required

        state = self.state

        seller_note = self.seller_note

        buyer_note = self.buyer_note

        flagged_reason = self.flagged_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if label is not UNSET:
            field_dict["label"] = label
        if required is not UNSET:
            field_dict["required"] = required
        if state is not UNSET:
            field_dict["state"] = state
        if seller_note is not UNSET:
            field_dict["seller_note"] = seller_note
        if buyer_note is not UNSET:
            field_dict["buyer_note"] = buyer_note
        if flagged_reason is not UNSET:
            field_dict["flagged_reason"] = flagged_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        label = d.pop("label", UNSET)

        required = d.pop("required", UNSET)

        state = d.pop("state", UNSET)

        seller_note = d.pop("seller_note", UNSET)

        buyer_note = d.pop("buyer_note", UNSET)

        flagged_reason = d.pop("flagged_reason", UNSET)

        marketplace_dispute_detail_handover_items_item = cls(
            id=id,
            label=label,
            required=required,
            state=state,
            seller_note=seller_note,
            buyer_note=buyer_note,
            flagged_reason=flagged_reason,
        )

        marketplace_dispute_detail_handover_items_item.additional_properties = d
        return marketplace_dispute_detail_handover_items_item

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
