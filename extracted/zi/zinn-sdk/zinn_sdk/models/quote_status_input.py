from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.quote_status_input_status import QuoteStatusInputStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="QuoteStatusInput")


@_attrs_define
class QuoteStatusInput:
    """
    Attributes:
        status (QuoteStatusInputStatus): ⛔ A contact message may only move to `closed` — it has no price to agree, and
            marking one `won` would count a reply as revenue.
        quoted_amount_minor (int | None | Unset): Required when moving to `quoted`: a request marked quoted with no
            figure cannot be converted later, and nobody reading the queue can tell what the customer was told.
        quoted_currency (str | Unset):
        note (str | Unset): Appended to `internal_notes` with the author and a timestamp.
        country (str | Unset): The buyer's country (ISO alpha-2), recorded when the public form did not ask for it.
            Drafting an invoice from the quote needs it, because it decides the tax. Blank leaves the stored country
            unchanged; an unknown code is a `422` naming `country`.
    """

    status: QuoteStatusInputStatus
    quoted_amount_minor: int | None | Unset = UNSET
    quoted_currency: str | Unset = UNSET
    note: str | Unset = UNSET
    country: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        quoted_amount_minor: int | None | Unset
        if isinstance(self.quoted_amount_minor, Unset):
            quoted_amount_minor = UNSET
        else:
            quoted_amount_minor = self.quoted_amount_minor

        quoted_currency = self.quoted_currency

        note = self.note

        country = self.country

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
            }
        )
        if quoted_amount_minor is not UNSET:
            field_dict["quoted_amount_minor"] = quoted_amount_minor
        if quoted_currency is not UNSET:
            field_dict["quoted_currency"] = quoted_currency
        if note is not UNSET:
            field_dict["note"] = note
        if country is not UNSET:
            field_dict["country"] = country

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = QuoteStatusInputStatus(d.pop("status"))

        def _parse_quoted_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        quoted_amount_minor = _parse_quoted_amount_minor(d.pop("quoted_amount_minor", UNSET))

        quoted_currency = d.pop("quoted_currency", UNSET)

        note = d.pop("note", UNSET)

        country = d.pop("country", UNSET)

        quote_status_input = cls(
            status=status,
            quoted_amount_minor=quoted_amount_minor,
            quoted_currency=quoted_currency,
            note=note,
            country=country,
        )

        quote_status_input.additional_properties = d
        return quote_status_input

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
