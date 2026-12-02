from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.proposal_line_input import ProposalLineInput


T = TypeVar("T", bound="ProposalInput")


@_attrs_define
class ProposalInput:
    """
    Attributes:
        title (str | Unset):
        message (str | Unset):
        terms (str | Unset):
        currency (str | Unset):
        valid_until (datetime.date | None | Unset):
        agency_tax_rate_id (None | Unset | UUID):
        recipient_name (str | Unset):
        recipient_email (str | Unset):
        recipient_company (str | Unset):
        recipient_country (str | Unset):
        recipient_tax_id (str | Unset):
        recipient_locale (str | Unset):
        source_request_id (None | Unset | UUID):
        lines (list[ProposalLineInput] | Unset):
    """

    title: str | Unset = UNSET
    message: str | Unset = UNSET
    terms: str | Unset = UNSET
    currency: str | Unset = UNSET
    valid_until: datetime.date | None | Unset = UNSET
    agency_tax_rate_id: None | Unset | UUID = UNSET
    recipient_name: str | Unset = UNSET
    recipient_email: str | Unset = UNSET
    recipient_company: str | Unset = UNSET
    recipient_country: str | Unset = UNSET
    recipient_tax_id: str | Unset = UNSET
    recipient_locale: str | Unset = UNSET
    source_request_id: None | Unset | UUID = UNSET
    lines: list[ProposalLineInput] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        message = self.message

        terms = self.terms

        currency = self.currency

        valid_until: None | str | Unset
        if isinstance(self.valid_until, Unset):
            valid_until = UNSET
        elif isinstance(self.valid_until, datetime.date):
            valid_until = self.valid_until.isoformat()
        else:
            valid_until = self.valid_until

        agency_tax_rate_id: None | str | Unset
        if isinstance(self.agency_tax_rate_id, Unset):
            agency_tax_rate_id = UNSET
        elif isinstance(self.agency_tax_rate_id, UUID):
            agency_tax_rate_id = str(self.agency_tax_rate_id)
        else:
            agency_tax_rate_id = self.agency_tax_rate_id

        recipient_name = self.recipient_name

        recipient_email = self.recipient_email

        recipient_company = self.recipient_company

        recipient_country = self.recipient_country

        recipient_tax_id = self.recipient_tax_id

        recipient_locale = self.recipient_locale

        source_request_id: None | str | Unset
        if isinstance(self.source_request_id, Unset):
            source_request_id = UNSET
        elif isinstance(self.source_request_id, UUID):
            source_request_id = str(self.source_request_id)
        else:
            source_request_id = self.source_request_id

        lines: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.lines, Unset):
            lines = []
            for lines_item_data in self.lines:
                lines_item = lines_item_data.to_dict()
                lines.append(lines_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if title is not UNSET:
            field_dict["title"] = title
        if message is not UNSET:
            field_dict["message"] = message
        if terms is not UNSET:
            field_dict["terms"] = terms
        if currency is not UNSET:
            field_dict["currency"] = currency
        if valid_until is not UNSET:
            field_dict["valid_until"] = valid_until
        if agency_tax_rate_id is not UNSET:
            field_dict["agency_tax_rate_id"] = agency_tax_rate_id
        if recipient_name is not UNSET:
            field_dict["recipient_name"] = recipient_name
        if recipient_email is not UNSET:
            field_dict["recipient_email"] = recipient_email
        if recipient_company is not UNSET:
            field_dict["recipient_company"] = recipient_company
        if recipient_country is not UNSET:
            field_dict["recipient_country"] = recipient_country
        if recipient_tax_id is not UNSET:
            field_dict["recipient_tax_id"] = recipient_tax_id
        if recipient_locale is not UNSET:
            field_dict["recipient_locale"] = recipient_locale
        if source_request_id is not UNSET:
            field_dict["source_request_id"] = source_request_id
        if lines is not UNSET:
            field_dict["lines"] = lines

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.proposal_line_input import ProposalLineInput  # noqa: PLC0415

        d = dict(src_dict)
        title = d.pop("title", UNSET)

        message = d.pop("message", UNSET)

        terms = d.pop("terms", UNSET)

        currency = d.pop("currency", UNSET)

        def _parse_valid_until(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                valid_until_type_0 = datetime.date.fromisoformat(data)

                return valid_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        valid_until = _parse_valid_until(d.pop("valid_until", UNSET))

        def _parse_agency_tax_rate_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                agency_tax_rate_id_type_0 = UUID(data)

                return agency_tax_rate_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        agency_tax_rate_id = _parse_agency_tax_rate_id(d.pop("agency_tax_rate_id", UNSET))

        recipient_name = d.pop("recipient_name", UNSET)

        recipient_email = d.pop("recipient_email", UNSET)

        recipient_company = d.pop("recipient_company", UNSET)

        recipient_country = d.pop("recipient_country", UNSET)

        recipient_tax_id = d.pop("recipient_tax_id", UNSET)

        recipient_locale = d.pop("recipient_locale", UNSET)

        def _parse_source_request_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_request_id_type_0 = UUID(data)

                return source_request_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        source_request_id = _parse_source_request_id(d.pop("source_request_id", UNSET))

        _lines = d.pop("lines", UNSET)
        lines: list[ProposalLineInput] | Unset = UNSET
        if _lines is not UNSET:
            lines = []
            for lines_item_data in _lines:
                lines_item = ProposalLineInput.from_dict(lines_item_data)

                lines.append(lines_item)

        proposal_input = cls(
            title=title,
            message=message,
            terms=terms,
            currency=currency,
            valid_until=valid_until,
            agency_tax_rate_id=agency_tax_rate_id,
            recipient_name=recipient_name,
            recipient_email=recipient_email,
            recipient_company=recipient_company,
            recipient_country=recipient_country,
            recipient_tax_id=recipient_tax_id,
            recipient_locale=recipient_locale,
            source_request_id=source_request_id,
            lines=lines,
        )

        proposal_input.additional_properties = d
        return proposal_input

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
