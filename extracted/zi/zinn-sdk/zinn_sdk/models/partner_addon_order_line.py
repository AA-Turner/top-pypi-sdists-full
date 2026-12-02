from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerAddonOrderLine")


@_attrs_define
class PartnerAddonOrderLine:
    """
    Attributes:
        kind (str): Always `extra` (an add-on).
        code (str): The add-on code.
        description (str):
        interval (str): `monthly` or `one_off`.
        term_months (int): `1` on a monthly add-on, `0` on a one-off.
        currency (str):
        amount_minor (int):
        purchase_id (None | UUID): The purchase fulfilment made of this line once paid; `null` before.
        purchase_status (None | str): That purchase's status — `fulfilling`, `awaiting_staff` (work a person does),
            `completed`, `failed` or `refunded`; `null` before payment.
    """

    kind: str
    code: str
    description: str
    interval: str
    term_months: int
    currency: str
    amount_minor: int
    purchase_id: None | UUID
    purchase_status: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind

        code = self.code

        description = self.description

        interval = self.interval

        term_months = self.term_months

        currency = self.currency

        amount_minor = self.amount_minor

        purchase_id: None | str
        if isinstance(self.purchase_id, UUID):
            purchase_id = str(self.purchase_id)
        else:
            purchase_id = self.purchase_id

        purchase_status: None | str
        purchase_status = self.purchase_status

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "code": code,
                "description": description,
                "interval": interval,
                "term_months": term_months,
                "currency": currency,
                "amount_minor": amount_minor,
                "purchase_id": purchase_id,
                "purchase_status": purchase_status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = d.pop("kind")

        code = d.pop("code")

        description = d.pop("description")

        interval = d.pop("interval")

        term_months = d.pop("term_months")

        currency = d.pop("currency")

        amount_minor = d.pop("amount_minor")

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

        def _parse_purchase_status(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        purchase_status = _parse_purchase_status(d.pop("purchase_status"))

        partner_addon_order_line = cls(
            kind=kind,
            code=code,
            description=description,
            interval=interval,
            term_months=term_months,
            currency=currency,
            amount_minor=amount_minor,
            purchase_id=purchase_id,
            purchase_status=purchase_status,
        )

        partner_addon_order_line.additional_properties = d
        return partner_addon_order_line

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
