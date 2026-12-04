from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.lead_purchase_filters import LeadPurchaseFilters


T = TypeVar("T", bound="LeadPurchase")


@_attrs_define
class LeadPurchase:
    """
    Attributes:
        id (UUID):
        kind (str):
        status (str):
        requested (int):
        delivered (int):
        unit_price_micros (int):
        total_minor (int):
        currency (str):
        created_at (datetime.datetime):
        filters (LeadPurchaseFilters | Unset):
        error_kind (str | Unset):
    """

    id: UUID
    kind: str
    status: str
    requested: int
    delivered: int
    unit_price_micros: int
    total_minor: int
    currency: str
    created_at: datetime.datetime
    filters: LeadPurchaseFilters | Unset = UNSET
    error_kind: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind

        status = self.status

        requested = self.requested

        delivered = self.delivered

        unit_price_micros = self.unit_price_micros

        total_minor = self.total_minor

        currency = self.currency

        created_at = self.created_at.isoformat()

        filters: dict[str, Any] | Unset = UNSET
        if not isinstance(self.filters, Unset):
            filters = self.filters.to_dict()

        error_kind = self.error_kind

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "status": status,
                "requested": requested,
                "delivered": delivered,
                "unit_price_micros": unit_price_micros,
                "total_minor": total_minor,
                "currency": currency,
                "created_at": created_at,
            }
        )
        if filters is not UNSET:
            field_dict["filters"] = filters
        if error_kind is not UNSET:
            field_dict["error_kind"] = error_kind

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.lead_purchase_filters import LeadPurchaseFilters  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = d.pop("kind")

        status = d.pop("status")

        requested = d.pop("requested")

        delivered = d.pop("delivered")

        unit_price_micros = d.pop("unit_price_micros")

        total_minor = d.pop("total_minor")

        currency = d.pop("currency")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        _filters = d.pop("filters", UNSET)
        filters: LeadPurchaseFilters | Unset
        if isinstance(_filters, Unset):
            filters = UNSET
        else:
            filters = LeadPurchaseFilters.from_dict(_filters)

        error_kind = d.pop("error_kind", UNSET)

        lead_purchase = cls(
            id=id,
            kind=kind,
            status=status,
            requested=requested,
            delivered=delivered,
            unit_price_micros=unit_price_micros,
            total_minor=total_minor,
            currency=currency,
            created_at=created_at,
            filters=filters,
            error_kind=error_kind,
        )

        lead_purchase.additional_properties = d
        return lead_purchase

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
