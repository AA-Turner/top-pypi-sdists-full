from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_payout_statement_vat_treatment import MarketplacePayoutStatementVatTreatment
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_payout_statement_customer import MarketplacePayoutStatementCustomer
    from ..models.marketplace_payout_statement_lines_item import MarketplacePayoutStatementLinesItem
    from ..models.marketplace_payout_statement_supplier import MarketplacePayoutStatementSupplier


T = TypeVar("T", bound="MarketplacePayoutStatement")


@_attrs_define
class MarketplacePayoutStatement:
    """One payout's statement, which is also the self-billed invoice Zinn Digital® raises on the seller's behalf under the
    self-billing agreement (docs/78 §11.4, §13.2; docs/82 §8). The dashboard renders it in the seller's own locale —
    `vat_treatment` is a CODE it words.

        Attributes:
            payout_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            statement_number (str):
            issued_at (datetime.datetime):
            currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
            supplier (MarketplacePayoutStatementSupplier): The seller — the supplier on a self-billed invoice.
            customer (MarketplacePayoutStatementCustomer): Our issuing legal entity — the customer on a self-billed invoice.
            vat_treatment (MarketplacePayoutStatementVatTreatment):
            lines (list[MarketplacePayoutStatementLinesItem]):
            total_owed_minor (int):
            fee_minor (int):
            paid_minor (int):
            method (str):
            credit_only (bool): True when paid as Zinn® account credit — spend-only (owner ruling 2026-10-25): it is spent
                on hosting, plugins and services and is never withdrawn or converted to cash.
            destination (str | Unset): The destination MASKED — never the full address.
            external_ref (str | Unset):
    """

    payout_id: UUID
    statement_number: str
    issued_at: datetime.datetime
    currency: str
    supplier: MarketplacePayoutStatementSupplier
    customer: MarketplacePayoutStatementCustomer
    vat_treatment: MarketplacePayoutStatementVatTreatment
    lines: list[MarketplacePayoutStatementLinesItem]
    total_owed_minor: int
    fee_minor: int
    paid_minor: int
    method: str
    credit_only: bool
    destination: str | Unset = UNSET
    external_ref: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        payout_id = str(self.payout_id)

        statement_number = self.statement_number

        issued_at = self.issued_at.isoformat()

        currency = self.currency

        supplier = self.supplier.to_dict()

        customer = self.customer.to_dict()

        vat_treatment = self.vat_treatment.value

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        total_owed_minor = self.total_owed_minor

        fee_minor = self.fee_minor

        paid_minor = self.paid_minor

        method = self.method

        credit_only = self.credit_only

        destination = self.destination

        external_ref = self.external_ref

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "payout_id": payout_id,
                "statement_number": statement_number,
                "issued_at": issued_at,
                "currency": currency,
                "supplier": supplier,
                "customer": customer,
                "vat_treatment": vat_treatment,
                "lines": lines,
                "total_owed_minor": total_owed_minor,
                "fee_minor": fee_minor,
                "paid_minor": paid_minor,
                "method": method,
                "credit_only": credit_only,
            }
        )
        if destination is not UNSET:
            field_dict["destination"] = destination
        if external_ref is not UNSET:
            field_dict["external_ref"] = external_ref

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_payout_statement_customer import MarketplacePayoutStatementCustomer  # noqa: PLC0415
        from ..models.marketplace_payout_statement_lines_item import MarketplacePayoutStatementLinesItem  # noqa: PLC0415
        from ..models.marketplace_payout_statement_supplier import MarketplacePayoutStatementSupplier  # noqa: PLC0415

        d = dict(src_dict)
        payout_id = UUID(d.pop("payout_id"))

        statement_number = d.pop("statement_number")

        issued_at = datetime.datetime.fromisoformat(d.pop("issued_at"))

        currency = d.pop("currency")

        supplier = MarketplacePayoutStatementSupplier.from_dict(d.pop("supplier"))

        customer = MarketplacePayoutStatementCustomer.from_dict(d.pop("customer"))

        vat_treatment = MarketplacePayoutStatementVatTreatment(d.pop("vat_treatment"))

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = MarketplacePayoutStatementLinesItem.from_dict(lines_item_data)

            lines.append(lines_item)

        total_owed_minor = d.pop("total_owed_minor")

        fee_minor = d.pop("fee_minor")

        paid_minor = d.pop("paid_minor")

        method = d.pop("method")

        credit_only = d.pop("credit_only")

        destination = d.pop("destination", UNSET)

        external_ref = d.pop("external_ref", UNSET)

        marketplace_payout_statement = cls(
            payout_id=payout_id,
            statement_number=statement_number,
            issued_at=issued_at,
            currency=currency,
            supplier=supplier,
            customer=customer,
            vat_treatment=vat_treatment,
            lines=lines,
            total_owed_minor=total_owed_minor,
            fee_minor=fee_minor,
            paid_minor=paid_minor,
            method=method,
            credit_only=credit_only,
            destination=destination,
            external_ref=external_ref,
        )

        marketplace_payout_statement.additional_properties = d
        return marketplace_payout_statement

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
