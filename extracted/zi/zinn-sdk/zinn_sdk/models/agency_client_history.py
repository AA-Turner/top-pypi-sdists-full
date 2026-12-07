from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_client_history_invoiced_by_currency import AgencyClientHistoryInvoicedByCurrency
    from ..models.agency_client_history_outstanding_by_currency import AgencyClientHistoryOutstandingByCurrency
    from ..models.agency_invoice import AgencyInvoice


T = TypeVar("T", bound="AgencyClientHistory")


@_attrs_define
class AgencyClientHistory:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):
        currency (str):
        contact_name (str | Unset):
        email (str | Unset):
        phone (str | Unset):
        address (str | Unset):
        tax_number_label (str | Unset):
        tax_number (str | Unset):
        country (None | str | Unset): ISO-3166-1 alpha-2, optional. Required only to bill this client on Zinn®'s own
            checkout (the platform organisation), where the country decides the VAT on the bill and is never guessed.
        locale (str | Unset): Which language this client's invoices and payment page render in. An agency in Berlin
            invoicing a French client sends a French invoice.
        notes (str | Unset):
        archived (bool | Unset):
        created_at (datetime.datetime | Unset):
        invoices (list[AgencyInvoice] | Unset):
        outstanding_minor (int | Unset): What this client still owes in THEIR OWN `currency`, in minor units. ⛔ Only
            invoices in that currency count; never a sum across currencies (§2.8). Use `outstanding_by_currency` for the
            full picture.
        invoiced_total_minor (int | Unset): Everything billed to them in their own `currency`, void invoices excluded.
            Use `invoiced_by_currency` for every currency.
        outstanding_by_currency (AgencyClientHistoryOutstandingByCurrency | Unset): What this client still owes, one
            integer minor-unit total per ISO currency code (e.g. `{"EUR": 5000, "GBP": 20000}`). Currencies are never added
            together.
        invoiced_by_currency (AgencyClientHistoryInvoicedByCurrency | Unset): Everything billed to them, void invoices
            excluded, one minor-unit total per ISO currency code.
    """

    id: UUID
    name: str
    currency: str
    contact_name: str | Unset = UNSET
    email: str | Unset = UNSET
    phone: str | Unset = UNSET
    address: str | Unset = UNSET
    tax_number_label: str | Unset = UNSET
    tax_number: str | Unset = UNSET
    country: None | str | Unset = UNSET
    locale: str | Unset = UNSET
    notes: str | Unset = UNSET
    archived: bool | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    invoices: list[AgencyInvoice] | Unset = UNSET
    outstanding_minor: int | Unset = UNSET
    invoiced_total_minor: int | Unset = UNSET
    outstanding_by_currency: AgencyClientHistoryOutstandingByCurrency | Unset = UNSET
    invoiced_by_currency: AgencyClientHistoryInvoicedByCurrency | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        currency = self.currency

        contact_name = self.contact_name

        email = self.email

        phone = self.phone

        address = self.address

        tax_number_label = self.tax_number_label

        tax_number = self.tax_number

        country: None | str | Unset
        if isinstance(self.country, Unset):
            country = UNSET
        else:
            country = self.country

        locale = self.locale

        notes = self.notes

        archived = self.archived

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        invoices: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.invoices, Unset):
            invoices = []
            for invoices_item_data in self.invoices:
                invoices_item = invoices_item_data.to_dict()
                invoices.append(invoices_item)

        outstanding_minor = self.outstanding_minor

        invoiced_total_minor = self.invoiced_total_minor

        outstanding_by_currency: dict[str, Any] | Unset = UNSET
        if not isinstance(self.outstanding_by_currency, Unset):
            outstanding_by_currency = self.outstanding_by_currency.to_dict()

        invoiced_by_currency: dict[str, Any] | Unset = UNSET
        if not isinstance(self.invoiced_by_currency, Unset):
            invoiced_by_currency = self.invoiced_by_currency.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "currency": currency,
            }
        )
        if contact_name is not UNSET:
            field_dict["contact_name"] = contact_name
        if email is not UNSET:
            field_dict["email"] = email
        if phone is not UNSET:
            field_dict["phone"] = phone
        if address is not UNSET:
            field_dict["address"] = address
        if tax_number_label is not UNSET:
            field_dict["tax_number_label"] = tax_number_label
        if tax_number is not UNSET:
            field_dict["tax_number"] = tax_number
        if country is not UNSET:
            field_dict["country"] = country
        if locale is not UNSET:
            field_dict["locale"] = locale
        if notes is not UNSET:
            field_dict["notes"] = notes
        if archived is not UNSET:
            field_dict["archived"] = archived
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if invoices is not UNSET:
            field_dict["invoices"] = invoices
        if outstanding_minor is not UNSET:
            field_dict["outstanding_minor"] = outstanding_minor
        if invoiced_total_minor is not UNSET:
            field_dict["invoiced_total_minor"] = invoiced_total_minor
        if outstanding_by_currency is not UNSET:
            field_dict["outstanding_by_currency"] = outstanding_by_currency
        if invoiced_by_currency is not UNSET:
            field_dict["invoiced_by_currency"] = invoiced_by_currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_client_history_invoiced_by_currency import AgencyClientHistoryInvoicedByCurrency  # noqa: PLC0415
        from ..models.agency_client_history_outstanding_by_currency import AgencyClientHistoryOutstandingByCurrency  # noqa: PLC0415
        from ..models.agency_invoice import AgencyInvoice  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        currency = d.pop("currency")

        contact_name = d.pop("contact_name", UNSET)

        email = d.pop("email", UNSET)

        phone = d.pop("phone", UNSET)

        address = d.pop("address", UNSET)

        tax_number_label = d.pop("tax_number_label", UNSET)

        tax_number = d.pop("tax_number", UNSET)

        def _parse_country(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        country = _parse_country(d.pop("country", UNSET))

        locale = d.pop("locale", UNSET)

        notes = d.pop("notes", UNSET)

        archived = d.pop("archived", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _invoices = d.pop("invoices", UNSET)
        invoices: list[AgencyInvoice] | Unset = UNSET
        if _invoices is not UNSET:
            invoices = []
            for invoices_item_data in _invoices:
                invoices_item = AgencyInvoice.from_dict(invoices_item_data)

                invoices.append(invoices_item)

        outstanding_minor = d.pop("outstanding_minor", UNSET)

        invoiced_total_minor = d.pop("invoiced_total_minor", UNSET)

        _outstanding_by_currency = d.pop("outstanding_by_currency", UNSET)
        outstanding_by_currency: AgencyClientHistoryOutstandingByCurrency | Unset
        if isinstance(_outstanding_by_currency, Unset):
            outstanding_by_currency = UNSET
        else:
            outstanding_by_currency = AgencyClientHistoryOutstandingByCurrency.from_dict(_outstanding_by_currency)

        _invoiced_by_currency = d.pop("invoiced_by_currency", UNSET)
        invoiced_by_currency: AgencyClientHistoryInvoicedByCurrency | Unset
        if isinstance(_invoiced_by_currency, Unset):
            invoiced_by_currency = UNSET
        else:
            invoiced_by_currency = AgencyClientHistoryInvoicedByCurrency.from_dict(_invoiced_by_currency)

        agency_client_history = cls(
            id=id,
            name=name,
            currency=currency,
            contact_name=contact_name,
            email=email,
            phone=phone,
            address=address,
            tax_number_label=tax_number_label,
            tax_number=tax_number,
            country=country,
            locale=locale,
            notes=notes,
            archived=archived,
            created_at=created_at,
            invoices=invoices,
            outstanding_minor=outstanding_minor,
            invoiced_total_minor=invoiced_total_minor,
            outstanding_by_currency=outstanding_by_currency,
            invoiced_by_currency=invoiced_by_currency,
        )

        agency_client_history.additional_properties = d
        return agency_client_history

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
