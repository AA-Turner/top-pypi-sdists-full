from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.leads_dispute_list_response_200_results_item_reason import LeadsDisputeListResponse200ResultsItemReason
from ..models.leads_dispute_list_response_200_results_item_status import LeadsDisputeListResponse200ResultsItemStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="LeadsDisputeListResponse200ResultsItem")


@_attrs_define
class LeadsDisputeListResponse200ResultsItem:
    """
    Attributes:
        id (UUID):
        item_id (UUID):
        purchase_id (UUID):
        reason (LeadsDisputeListResponse200ResultsItemReason):
        status (LeadsDisputeListResponse200ResultsItemStatus):
        credit_minor (int): Zinn® credit granted, in minor units of `currency` (0 until credited).
        currency (str):
        note (str | Unset):
        created_at (datetime.datetime | None | Unset):
        decided_at (datetime.datetime | None | Unset):
    """

    id: UUID
    item_id: UUID
    purchase_id: UUID
    reason: LeadsDisputeListResponse200ResultsItemReason
    status: LeadsDisputeListResponse200ResultsItemStatus
    credit_minor: int
    currency: str
    note: str | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    decided_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        item_id = str(self.item_id)

        purchase_id = str(self.purchase_id)

        reason = self.reason.value

        status = self.status.value

        credit_minor = self.credit_minor

        currency = self.currency

        note = self.note

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        decided_at: None | str | Unset
        if isinstance(self.decided_at, Unset):
            decided_at = UNSET
        elif isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "item_id": item_id,
                "purchase_id": purchase_id,
                "reason": reason,
                "status": status,
                "credit_minor": credit_minor,
                "currency": currency,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if decided_at is not UNSET:
            field_dict["decided_at"] = decided_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        item_id = UUID(d.pop("item_id"))

        purchase_id = UUID(d.pop("purchase_id"))

        reason = LeadsDisputeListResponse200ResultsItemReason(d.pop("reason"))

        status = LeadsDisputeListResponse200ResultsItemStatus(d.pop("status"))

        credit_minor = d.pop("credit_minor")

        currency = d.pop("currency")

        note = d.pop("note", UNSET)

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        def _parse_decided_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        decided_at = _parse_decided_at(d.pop("decided_at", UNSET))

        leads_dispute_list_response_200_results_item = cls(
            id=id,
            item_id=item_id,
            purchase_id=purchase_id,
            reason=reason,
            status=status,
            credit_minor=credit_minor,
            currency=currency,
            note=note,
            created_at=created_at,
            decided_at=decided_at,
        )

        leads_dispute_list_response_200_results_item.additional_properties = d
        return leads_dispute_list_response_200_results_item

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
