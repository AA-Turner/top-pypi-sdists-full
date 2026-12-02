from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.held_invoice_resolution_treatment import HeldInvoiceResolutionTreatment
from ..types import UNSET, Unset

T = TypeVar("T", bound="HeldInvoiceResolution")


@_attrs_define
class HeldInvoiceResolution:
    """
    Attributes:
        treatment (HeldInvoiceResolutionTreatment):
        reason (str):
        country (str): ISO 3166-1 alpha-2
        decided_by (str):
        decided_at (datetime.datetime):
        ticket_id (None | Unset | UUID):
        invoice_id (None | Unset | UUID):
        invoice_number (None | str | Unset):
    """

    treatment: HeldInvoiceResolutionTreatment
    reason: str
    country: str
    decided_by: str
    decided_at: datetime.datetime
    ticket_id: None | Unset | UUID = UNSET
    invoice_id: None | Unset | UUID = UNSET
    invoice_number: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        treatment = self.treatment.value

        reason = self.reason

        country = self.country

        decided_by = self.decided_by

        decided_at = self.decided_at.isoformat()

        ticket_id: None | str | Unset
        if isinstance(self.ticket_id, Unset):
            ticket_id = UNSET
        elif isinstance(self.ticket_id, UUID):
            ticket_id = str(self.ticket_id)
        else:
            ticket_id = self.ticket_id

        invoice_id: None | str | Unset
        if isinstance(self.invoice_id, Unset):
            invoice_id = UNSET
        elif isinstance(self.invoice_id, UUID):
            invoice_id = str(self.invoice_id)
        else:
            invoice_id = self.invoice_id

        invoice_number: None | str | Unset
        if isinstance(self.invoice_number, Unset):
            invoice_number = UNSET
        else:
            invoice_number = self.invoice_number

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "treatment": treatment,
                "reason": reason,
                "country": country,
                "decided_by": decided_by,
                "decided_at": decided_at,
            }
        )
        if ticket_id is not UNSET:
            field_dict["ticket_id"] = ticket_id
        if invoice_id is not UNSET:
            field_dict["invoice_id"] = invoice_id
        if invoice_number is not UNSET:
            field_dict["invoice_number"] = invoice_number

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        treatment = HeldInvoiceResolutionTreatment(d.pop("treatment"))

        reason = d.pop("reason")

        country = d.pop("country")

        decided_by = d.pop("decided_by")

        decided_at = datetime.datetime.fromisoformat(d.pop("decided_at"))

        def _parse_ticket_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ticket_id_type_0 = UUID(data)

                return ticket_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        ticket_id = _parse_ticket_id(d.pop("ticket_id", UNSET))

        def _parse_invoice_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                invoice_id_type_0 = UUID(data)

                return invoice_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        invoice_id = _parse_invoice_id(d.pop("invoice_id", UNSET))

        def _parse_invoice_number(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        invoice_number = _parse_invoice_number(d.pop("invoice_number", UNSET))

        held_invoice_resolution = cls(
            treatment=treatment,
            reason=reason,
            country=country,
            decided_by=decided_by,
            decided_at=decided_at,
            ticket_id=ticket_id,
            invoice_id=invoice_id,
            invoice_number=invoice_number,
        )

        held_invoice_resolution.additional_properties = d
        return held_invoice_resolution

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
