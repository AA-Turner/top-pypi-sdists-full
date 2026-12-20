from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_client_extra_purchase_billed_to import ResellerClientExtraPurchaseBilledTo
from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerClientExtraPurchase")


@_attrs_define
class ResellerClientExtraPurchase:
    """
    Attributes:
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        extra_code (str):
        status (str):
        amount_minor (int):
        currency (str):
        billed_to (ResellerClientExtraPurchaseBilledTo | Unset):
        ends_at (datetime.datetime | None | Unset): When a reseller-billed product was stopped; null while it runs.
    """

    purchase_id: UUID
    extra_code: str
    status: str
    amount_minor: int
    currency: str
    billed_to: ResellerClientExtraPurchaseBilledTo | Unset = UNSET
    ends_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        purchase_id = str(self.purchase_id)

        extra_code = self.extra_code

        status = self.status

        amount_minor = self.amount_minor

        currency = self.currency

        billed_to: str | Unset = UNSET
        if not isinstance(self.billed_to, Unset):
            billed_to = self.billed_to.value

        ends_at: None | str | Unset
        if isinstance(self.ends_at, Unset):
            ends_at = UNSET
        elif isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "purchase_id": purchase_id,
                "extra_code": extra_code,
                "status": status,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )
        if billed_to is not UNSET:
            field_dict["billed_to"] = billed_to
        if ends_at is not UNSET:
            field_dict["ends_at"] = ends_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        purchase_id = UUID(d.pop("purchase_id"))

        extra_code = d.pop("extra_code")

        status = d.pop("status")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        _billed_to = d.pop("billed_to", UNSET)
        billed_to: ResellerClientExtraPurchaseBilledTo | Unset
        if isinstance(_billed_to, Unset):
            billed_to = UNSET
        else:
            billed_to = ResellerClientExtraPurchaseBilledTo(_billed_to)

        def _parse_ends_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        ends_at = _parse_ends_at(d.pop("ends_at", UNSET))

        reseller_client_extra_purchase = cls(
            purchase_id=purchase_id,
            extra_code=extra_code,
            status=status,
            amount_minor=amount_minor,
            currency=currency,
            billed_to=billed_to,
            ends_at=ends_at,
        )

        reseller_client_extra_purchase.additional_properties = d
        return reseller_client_extra_purchase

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
