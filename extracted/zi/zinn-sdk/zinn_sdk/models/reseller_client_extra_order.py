from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_client_extra_order_billed_to import ResellerClientExtraOrderBilledTo
from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerClientExtraOrder")


@_attrs_define
class ResellerClientExtraOrder:
    """
    Attributes:
        extra_code (str):
        currency (str | Unset): ISO-4217 code to charge in; defaults to the client's currency.
        site_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        billed_to (ResellerClientExtraOrderBilledTo | Unset): `reseller` when you bill the client yourself: nothing is
            charged to the client and the product is billed to you at your cost on your wholesale statement. Default:
            ResellerClientExtraOrderBilledTo.CLIENT.
        order_reference (str | Unset): Your own reference; a repeat returns the first purchase (reseller-billed).
    """

    extra_code: str
    currency: str | Unset = UNSET
    site_id: UUID | Unset = UNSET
    billed_to: ResellerClientExtraOrderBilledTo | Unset = ResellerClientExtraOrderBilledTo.CLIENT
    order_reference: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        extra_code = self.extra_code

        currency = self.currency

        site_id: str | Unset = UNSET
        if not isinstance(self.site_id, Unset):
            site_id = str(self.site_id)

        billed_to: str | Unset = UNSET
        if not isinstance(self.billed_to, Unset):
            billed_to = self.billed_to.value

        order_reference = self.order_reference

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "extra_code": extra_code,
            }
        )
        if currency is not UNSET:
            field_dict["currency"] = currency
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if billed_to is not UNSET:
            field_dict["billed_to"] = billed_to
        if order_reference is not UNSET:
            field_dict["order_reference"] = order_reference

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        extra_code = d.pop("extra_code")

        currency = d.pop("currency", UNSET)

        _site_id = d.pop("site_id", UNSET)
        site_id: UUID | Unset
        if isinstance(_site_id, Unset):
            site_id = UNSET
        else:
            site_id = UUID(_site_id)

        _billed_to = d.pop("billed_to", UNSET)
        billed_to: ResellerClientExtraOrderBilledTo | Unset
        if isinstance(_billed_to, Unset):
            billed_to = UNSET
        else:
            billed_to = ResellerClientExtraOrderBilledTo(_billed_to)

        order_reference = d.pop("order_reference", UNSET)

        reseller_client_extra_order = cls(
            extra_code=extra_code,
            currency=currency,
            site_id=site_id,
            billed_to=billed_to,
            order_reference=order_reference,
        )

        reseller_client_extra_order.additional_properties = d
        return reseller_client_extra_order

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
