from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.xero_invoice_link_state import XeroInvoiceLinkState
from ..types import UNSET, Unset

T = TypeVar("T", bound="XeroInvoiceLink")


@_attrs_define
class XeroInvoiceLink:
    """One Zinn® invoice's standing in the customer's Xero.

    Attributes:
        invoice_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        invoice_number (str):
        state (XeroInvoiceLinkState): `skipped` is a deliberate non-send with a reason (outside the 90-day backfill
            window, or the connection was disconnected), never a failure.
        xero_invoice_number (str | Unset): The number in the customer's Xero — always prefixed, so a bookkeeper can find
            it and so we can never mistake a customer's own record for one of ours.
        xero_status (str | Unset): What the customer's OWN books say about it. Read-only: we never write a payment back
            into their ledger.
        last_error (str | Unset):
        synced_at (datetime.datetime | None | Unset):
    """

    invoice_id: UUID
    invoice_number: str
    state: XeroInvoiceLinkState
    xero_invoice_number: str | Unset = UNSET
    xero_status: str | Unset = UNSET
    last_error: str | Unset = UNSET
    synced_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        invoice_id = str(self.invoice_id)

        invoice_number = self.invoice_number

        state = self.state.value

        xero_invoice_number = self.xero_invoice_number

        xero_status = self.xero_status

        last_error = self.last_error

        synced_at: None | str | Unset
        if isinstance(self.synced_at, Unset):
            synced_at = UNSET
        elif isinstance(self.synced_at, datetime.datetime):
            synced_at = self.synced_at.isoformat()
        else:
            synced_at = self.synced_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "invoiceId": invoice_id,
                "invoiceNumber": invoice_number,
                "state": state,
            }
        )
        if xero_invoice_number is not UNSET:
            field_dict["xeroInvoiceNumber"] = xero_invoice_number
        if xero_status is not UNSET:
            field_dict["xeroStatus"] = xero_status
        if last_error is not UNSET:
            field_dict["lastError"] = last_error
        if synced_at is not UNSET:
            field_dict["syncedAt"] = synced_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        invoice_id = UUID(d.pop("invoiceId"))

        invoice_number = d.pop("invoiceNumber")

        state = XeroInvoiceLinkState(d.pop("state"))

        xero_invoice_number = d.pop("xeroInvoiceNumber", UNSET)

        xero_status = d.pop("xeroStatus", UNSET)

        last_error = d.pop("lastError", UNSET)

        def _parse_synced_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        synced_at = _parse_synced_at(d.pop("syncedAt", UNSET))

        xero_invoice_link = cls(
            invoice_id=invoice_id,
            invoice_number=invoice_number,
            state=state,
            xero_invoice_number=xero_invoice_number,
            xero_status=xero_status,
            last_error=last_error,
            synced_at=synced_at,
        )

        xero_invoice_link.additional_properties = d
        return xero_invoice_link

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
