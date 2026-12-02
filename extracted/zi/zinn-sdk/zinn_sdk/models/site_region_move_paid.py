from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_region_move_paid_status import SiteRegionMovePaidStatus

T = TypeVar("T", bound="SiteRegionMovePaid")


@_attrs_define
class SiteRegionMovePaid:
    """The fee for a paid move was taken; the move starts from that purchase's fulfilment within moments (read
    `active_move` on `getSiteRegionMove`).

        Attributes:
            charge_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            purchase_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            status (SiteRegionMovePaidStatus):
            region (str):
            amount_minor (int): NET minor units charged.
            currency (str):
    """

    charge_id: UUID
    purchase_id: UUID
    status: SiteRegionMovePaidStatus
    region: str
    amount_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        charge_id = str(self.charge_id)

        purchase_id = str(self.purchase_id)

        status = self.status.value

        region = self.region

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "charge_id": charge_id,
                "purchase_id": purchase_id,
                "status": status,
                "region": region,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        charge_id = UUID(d.pop("charge_id"))

        purchase_id = UUID(d.pop("purchase_id"))

        status = SiteRegionMovePaidStatus(d.pop("status"))

        region = d.pop("region")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        site_region_move_paid = cls(
            charge_id=charge_id,
            purchase_id=purchase_id,
            status=status,
            region=region,
            amount_minor=amount_minor,
            currency=currency,
        )

        site_region_move_paid.additional_properties = d
        return site_region_move_paid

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
