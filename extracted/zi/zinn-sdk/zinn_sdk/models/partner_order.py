from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_order_settlement import PartnerOrderSettlement
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_order_line import PartnerOrderLine


T = TypeVar("T", bound="PartnerOrder")


@_attrs_define
class PartnerOrder:
    """
    Attributes:
        order_id (UUID):
        human_ref (str): The reference the payment page returns to you as `?order=`.
        org_id (UUID):
        status (str): `pending_payment` for a freshly placed order; afterwards the order's lifecycle (`paid`,
            `fulfilling`, `completed`, `partially_fulfilled`, `canceled`, …).
        currency (str):
        subtotal_minor (int):
        tax_minor (int):
        total_minor (int):
        lines (list[PartnerOrderLine]):
        pay_url (None | str | Unset): Only in the response that placed (or replayed) the order: the hosted page the
            customer pays on. It carries a secret that is stored nowhere — treat it as one. `null` when the order is settled
            on account (`settlement: partner`).
        settlement (PartnerOrderSettlement | Unset): Domain orders only — who pays.
        test_mode (bool | Unset): Domain orders only — true when the customer is a partner TEST customer: the order is
            cancelled at once, nothing is registered, and its receivable is never billed.
        pay_expires_at (datetime.datetime | Unset):
    """

    order_id: UUID
    human_ref: str
    org_id: UUID
    status: str
    currency: str
    subtotal_minor: int
    tax_minor: int
    total_minor: int
    lines: list[PartnerOrderLine]
    pay_url: None | str | Unset = UNSET
    settlement: PartnerOrderSettlement | Unset = UNSET
    test_mode: bool | Unset = UNSET
    pay_expires_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        order_id = str(self.order_id)

        human_ref = self.human_ref

        org_id = str(self.org_id)

        status = self.status

        currency = self.currency

        subtotal_minor = self.subtotal_minor

        tax_minor = self.tax_minor

        total_minor = self.total_minor

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        pay_url: None | str | Unset
        if isinstance(self.pay_url, Unset):
            pay_url = UNSET
        else:
            pay_url = self.pay_url

        settlement: str | Unset = UNSET
        if not isinstance(self.settlement, Unset):
            settlement = self.settlement.value

        test_mode = self.test_mode

        pay_expires_at: str | Unset = UNSET
        if not isinstance(self.pay_expires_at, Unset):
            pay_expires_at = self.pay_expires_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "order_id": order_id,
                "human_ref": human_ref,
                "org_id": org_id,
                "status": status,
                "currency": currency,
                "subtotal_minor": subtotal_minor,
                "tax_minor": tax_minor,
                "total_minor": total_minor,
                "lines": lines,
            }
        )
        if pay_url is not UNSET:
            field_dict["pay_url"] = pay_url
        if settlement is not UNSET:
            field_dict["settlement"] = settlement
        if test_mode is not UNSET:
            field_dict["test_mode"] = test_mode
        if pay_expires_at is not UNSET:
            field_dict["pay_expires_at"] = pay_expires_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_order_line import PartnerOrderLine  # noqa: PLC0415

        d = dict(src_dict)
        order_id = UUID(d.pop("order_id"))

        human_ref = d.pop("human_ref")

        org_id = UUID(d.pop("org_id"))

        status = d.pop("status")

        currency = d.pop("currency")

        subtotal_minor = d.pop("subtotal_minor")

        tax_minor = d.pop("tax_minor")

        total_minor = d.pop("total_minor")

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = PartnerOrderLine.from_dict(lines_item_data)

            lines.append(lines_item)

        def _parse_pay_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        pay_url = _parse_pay_url(d.pop("pay_url", UNSET))

        _settlement = d.pop("settlement", UNSET)
        settlement: PartnerOrderSettlement | Unset
        if isinstance(_settlement, Unset):
            settlement = UNSET
        else:
            settlement = PartnerOrderSettlement(_settlement)

        test_mode = d.pop("test_mode", UNSET)

        _pay_expires_at = d.pop("pay_expires_at", UNSET)
        pay_expires_at: datetime.datetime | Unset
        if isinstance(_pay_expires_at, Unset):
            pay_expires_at = UNSET
        else:
            pay_expires_at = datetime.datetime.fromisoformat(_pay_expires_at)

        partner_order = cls(
            order_id=order_id,
            human_ref=human_ref,
            org_id=org_id,
            status=status,
            currency=currency,
            subtotal_minor=subtotal_minor,
            tax_minor=tax_minor,
            total_minor=total_minor,
            lines=lines,
            pay_url=pay_url,
            settlement=settlement,
            test_mode=test_mode,
            pay_expires_at=pay_expires_at,
        )

        partner_order.additional_properties = d
        return partner_order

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
