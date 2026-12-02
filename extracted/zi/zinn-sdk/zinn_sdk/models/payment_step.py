from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PaymentStep")


@_attrs_define
class PaymentStep:
    """The order a one-click purchase was placed as, waiting for an on-session payment (Q225). Settle it with `payOrder` (a
    card, with `gateway`), `openPayPalOrder` + `capturePayPalOrder`, or the crypto invoice `payOrder` opens; read its
    total and tax from `getOrder`. Closing the step without paying may be reported with
    `reportOrderPaymentStepAbandoned`.

        Attributes:
            order_id (UUID):
            order_ref (str): The order's human reference, for the customer to quote. Example: ZD-ORD-0190F1A23B4C.
            purchase_id (None | UUID): The waiting `ExtraPurchase`, or null when the step is for a cart or order with no
                add-on purchase behind it (cart checkout and order Pay with nothing stored that can settle it, 1108#13).
            total_minor (int): The order total in minor units, tax included.
            currency (str):  Example: USD.
    """

    order_id: UUID
    order_ref: str
    purchase_id: None | UUID
    total_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order_id = str(self.order_id)

        order_ref = self.order_ref

        purchase_id: None | str
        if isinstance(self.purchase_id, UUID):
            purchase_id = str(self.purchase_id)
        else:
            purchase_id = self.purchase_id

        total_minor = self.total_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "order_ref": order_ref,
                "purchase_id": purchase_id,
                "total_minor": total_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        order_id = UUID(d.pop("order_id"))

        order_ref = d.pop("order_ref")

        def _parse_purchase_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                purchase_id_type_0 = UUID(data)

                return purchase_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        purchase_id = _parse_purchase_id(d.pop("purchase_id"))

        total_minor = d.pop("total_minor")

        currency = d.pop("currency")

        payment_step = cls(
            order_id=order_id,
            order_ref=order_ref,
            purchase_id=purchase_id,
            total_minor=total_minor,
            currency=currency,
        )

        payment_step.additional_properties = d
        return payment_step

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
