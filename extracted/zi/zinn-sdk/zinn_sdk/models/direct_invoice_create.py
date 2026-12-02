from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.direct_invoice_create_lines_item import DirectInvoiceCreateLinesItem


T = TypeVar("T", bound="DirectInvoiceCreate")


@_attrs_define
class DirectInvoiceCreate:
    """
    Attributes:
        recipient_email (str):
        recipient_country (str):
        currency (str):
        lines (list[DirectInvoiceCreateLinesItem]):
        reason (str): Why this is being raised. Stored on the row and in the audit log — the answer to a dispute a year
            from now.
        recipient_name (str | Unset):
        recipient_company (str | Unset):
        recipient_tax_id (str | Unset):
        address_line1 (str | Unset):
        address_line2 (str | Unset):
        city (str | Unset):
        region (str | Unset):
        postcode (str | Unset):
        locale (str | Unset):  Default: 'en'.
        due_on (datetime.date | None | Unset):
        notes (str | Unset):
        internal_note (str | Unset):
        send (bool | Unset): Email it immediately. Defaults to false so the destructive-by-omission direction is "a
            draft nobody received" rather than "a bill a stranger received". Default: False.
    """

    recipient_email: str
    recipient_country: str
    currency: str
    lines: list[DirectInvoiceCreateLinesItem]
    reason: str
    recipient_name: str | Unset = UNSET
    recipient_company: str | Unset = UNSET
    recipient_tax_id: str | Unset = UNSET
    address_line1: str | Unset = UNSET
    address_line2: str | Unset = UNSET
    city: str | Unset = UNSET
    region: str | Unset = UNSET
    postcode: str | Unset = UNSET
    locale: str | Unset = "en"
    due_on: datetime.date | None | Unset = UNSET
    notes: str | Unset = UNSET
    internal_note: str | Unset = UNSET
    send: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        recipient_email = self.recipient_email

        recipient_country = self.recipient_country

        currency = self.currency

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        reason = self.reason

        recipient_name = self.recipient_name

        recipient_company = self.recipient_company

        recipient_tax_id = self.recipient_tax_id

        address_line1 = self.address_line1

        address_line2 = self.address_line2

        city = self.city

        region = self.region

        postcode = self.postcode

        locale = self.locale

        due_on: None | str | Unset
        if isinstance(self.due_on, Unset):
            due_on = UNSET
        elif isinstance(self.due_on, datetime.date):
            due_on = self.due_on.isoformat()
        else:
            due_on = self.due_on

        notes = self.notes

        internal_note = self.internal_note

        send = self.send

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "recipient_email": recipient_email,
                "recipient_country": recipient_country,
                "currency": currency,
                "lines": lines,
                "reason": reason,
            }
        )
        if recipient_name is not UNSET:
            field_dict["recipient_name"] = recipient_name
        if recipient_company is not UNSET:
            field_dict["recipient_company"] = recipient_company
        if recipient_tax_id is not UNSET:
            field_dict["recipient_tax_id"] = recipient_tax_id
        if address_line1 is not UNSET:
            field_dict["address_line1"] = address_line1
        if address_line2 is not UNSET:
            field_dict["address_line2"] = address_line2
        if city is not UNSET:
            field_dict["city"] = city
        if region is not UNSET:
            field_dict["region"] = region
        if postcode is not UNSET:
            field_dict["postcode"] = postcode
        if locale is not UNSET:
            field_dict["locale"] = locale
        if due_on is not UNSET:
            field_dict["due_on"] = due_on
        if notes is not UNSET:
            field_dict["notes"] = notes
        if internal_note is not UNSET:
            field_dict["internal_note"] = internal_note
        if send is not UNSET:
            field_dict["send"] = send

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.direct_invoice_create_lines_item import DirectInvoiceCreateLinesItem  # noqa: PLC0415

        d = dict(src_dict)
        recipient_email = d.pop("recipient_email")

        recipient_country = d.pop("recipient_country")

        currency = d.pop("currency")

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = DirectInvoiceCreateLinesItem.from_dict(lines_item_data)

            lines.append(lines_item)

        reason = d.pop("reason")

        recipient_name = d.pop("recipient_name", UNSET)

        recipient_company = d.pop("recipient_company", UNSET)

        recipient_tax_id = d.pop("recipient_tax_id", UNSET)

        address_line1 = d.pop("address_line1", UNSET)

        address_line2 = d.pop("address_line2", UNSET)

        city = d.pop("city", UNSET)

        region = d.pop("region", UNSET)

        postcode = d.pop("postcode", UNSET)

        locale = d.pop("locale", UNSET)

        def _parse_due_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                due_on_type_0 = datetime.date.fromisoformat(data)

                return due_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        due_on = _parse_due_on(d.pop("due_on", UNSET))

        notes = d.pop("notes", UNSET)

        internal_note = d.pop("internal_note", UNSET)

        send = d.pop("send", UNSET)

        direct_invoice_create = cls(
            recipient_email=recipient_email,
            recipient_country=recipient_country,
            currency=currency,
            lines=lines,
            reason=reason,
            recipient_name=recipient_name,
            recipient_company=recipient_company,
            recipient_tax_id=recipient_tax_id,
            address_line1=address_line1,
            address_line2=address_line2,
            city=city,
            region=region,
            postcode=postcode,
            locale=locale,
            due_on=due_on,
            notes=notes,
            internal_note=internal_note,
            send=send,
        )

        direct_invoice_create.additional_properties = d
        return direct_invoice_create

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
