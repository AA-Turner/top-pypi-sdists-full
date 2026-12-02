from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.order_status import OrderStatus

T = TypeVar("T", bound="AdminOrderSummary")


@_attrs_define
class AdminOrderSummary:
    """One order as the staff order list shows it (#7255).

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        human_ref (str): The reference the customer and the staff e-mails quote.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_name (str):
        status (OrderStatus): An order's lifecycle state (docs/31 §4.3).
        currency (str):
        total_minor (int):
        line_count (int):
        fulfilment_status (None | str): The latest fulfilment run's status (pending, running, partial, completed,
            compensating, failed); null when none has started.
        placed_at (datetime.datetime | None):
        created_at (datetime.datetime):
    """

    id: UUID
    human_ref: str
    org_id: UUID
    org_name: str
    status: OrderStatus
    currency: str
    total_minor: int
    line_count: int
    fulfilment_status: None | str
    placed_at: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        human_ref = self.human_ref

        org_id = str(self.org_id)

        org_name = self.org_name

        status = self.status.value

        currency = self.currency

        total_minor = self.total_minor

        line_count = self.line_count

        fulfilment_status: None | str
        fulfilment_status = self.fulfilment_status

        placed_at: None | str
        if isinstance(self.placed_at, datetime.datetime):
            placed_at = self.placed_at.isoformat()
        else:
            placed_at = self.placed_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "human_ref": human_ref,
                "org_id": org_id,
                "org_name": org_name,
                "status": status,
                "currency": currency,
                "total_minor": total_minor,
                "line_count": line_count,
                "fulfilment_status": fulfilment_status,
                "placed_at": placed_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        human_ref = d.pop("human_ref")

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        status = OrderStatus(d.pop("status"))

        currency = d.pop("currency")

        total_minor = d.pop("total_minor")

        line_count = d.pop("line_count")

        def _parse_fulfilment_status(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        fulfilment_status = _parse_fulfilment_status(d.pop("fulfilment_status"))

        def _parse_placed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                placed_at_type_0 = datetime.datetime.fromisoformat(data)

                return placed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        placed_at = _parse_placed_at(d.pop("placed_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        admin_order_summary = cls(
            id=id,
            human_ref=human_ref,
            org_id=org_id,
            org_name=org_name,
            status=status,
            currency=currency,
            total_minor=total_minor,
            line_count=line_count,
            fulfilment_status=fulfilment_status,
            placed_at=placed_at,
            created_at=created_at,
        )

        admin_order_summary.additional_properties = d
        return admin_order_summary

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
