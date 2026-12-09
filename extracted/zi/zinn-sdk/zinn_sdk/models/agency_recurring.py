from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_recurring_cadence import AgencyRecurringCadence
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_invoice_line_write import AgencyInvoiceLineWrite


T = TypeVar("T", bound="AgencyRecurring")


@_attrs_define
class AgencyRecurring:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        client_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cadence (AgencyRecurringCadence):
        next_issue_on (datetime.date):
        active (bool):
        client_name (str | Unset):
        name (str | Unset):
        currency (str | Unset):
        lines (list[AgencyInvoiceLineWrite] | Unset):
        notes (str | Unset):
        reference (str | Unset):
        ends_on (datetime.date | None | Unset):
        auto_send (bool | Unset):
        runs_count (int | Unset):
        last_issued_on (datetime.date | None | Unset):
        last_invoice_id (None | Unset | UUID):
        last_error (str | Unset):
    """

    id: UUID
    client_id: UUID
    cadence: AgencyRecurringCadence
    next_issue_on: datetime.date
    active: bool
    client_name: str | Unset = UNSET
    name: str | Unset = UNSET
    currency: str | Unset = UNSET
    lines: list[AgencyInvoiceLineWrite] | Unset = UNSET
    notes: str | Unset = UNSET
    reference: str | Unset = UNSET
    ends_on: datetime.date | None | Unset = UNSET
    auto_send: bool | Unset = UNSET
    runs_count: int | Unset = UNSET
    last_issued_on: datetime.date | None | Unset = UNSET
    last_invoice_id: None | Unset | UUID = UNSET
    last_error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        client_id = str(self.client_id)

        cadence = self.cadence.value

        next_issue_on = self.next_issue_on.isoformat()

        active = self.active

        client_name = self.client_name

        name = self.name

        currency = self.currency

        lines: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.lines, Unset):
            lines = []
            for lines_item_data in self.lines:
                lines_item = lines_item_data.to_dict()
                lines.append(lines_item)

        notes = self.notes

        reference = self.reference

        ends_on: None | str | Unset
        if isinstance(self.ends_on, Unset):
            ends_on = UNSET
        elif isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        auto_send = self.auto_send

        runs_count = self.runs_count

        last_issued_on: None | str | Unset
        if isinstance(self.last_issued_on, Unset):
            last_issued_on = UNSET
        elif isinstance(self.last_issued_on, datetime.date):
            last_issued_on = self.last_issued_on.isoformat()
        else:
            last_issued_on = self.last_issued_on

        last_invoice_id: None | str | Unset
        if isinstance(self.last_invoice_id, Unset):
            last_invoice_id = UNSET
        elif isinstance(self.last_invoice_id, UUID):
            last_invoice_id = str(self.last_invoice_id)
        else:
            last_invoice_id = self.last_invoice_id

        last_error = self.last_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "client_id": client_id,
                "cadence": cadence,
                "next_issue_on": next_issue_on,
                "active": active,
            }
        )
        if client_name is not UNSET:
            field_dict["client_name"] = client_name
        if name is not UNSET:
            field_dict["name"] = name
        if currency is not UNSET:
            field_dict["currency"] = currency
        if lines is not UNSET:
            field_dict["lines"] = lines
        if notes is not UNSET:
            field_dict["notes"] = notes
        if reference is not UNSET:
            field_dict["reference"] = reference
        if ends_on is not UNSET:
            field_dict["ends_on"] = ends_on
        if auto_send is not UNSET:
            field_dict["auto_send"] = auto_send
        if runs_count is not UNSET:
            field_dict["runs_count"] = runs_count
        if last_issued_on is not UNSET:
            field_dict["last_issued_on"] = last_issued_on
        if last_invoice_id is not UNSET:
            field_dict["last_invoice_id"] = last_invoice_id
        if last_error is not UNSET:
            field_dict["last_error"] = last_error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_invoice_line_write import AgencyInvoiceLineWrite  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        client_id = UUID(d.pop("client_id"))

        cadence = AgencyRecurringCadence(d.pop("cadence"))

        next_issue_on = datetime.date.fromisoformat(d.pop("next_issue_on"))

        active = d.pop("active")

        client_name = d.pop("client_name", UNSET)

        name = d.pop("name", UNSET)

        currency = d.pop("currency", UNSET)

        _lines = d.pop("lines", UNSET)
        lines: list[AgencyInvoiceLineWrite] | Unset = UNSET
        if _lines is not UNSET:
            lines = []
            for lines_item_data in _lines:
                lines_item = AgencyInvoiceLineWrite.from_dict(lines_item_data)

                lines.append(lines_item)

        notes = d.pop("notes", UNSET)

        reference = d.pop("reference", UNSET)

        def _parse_ends_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        ends_on = _parse_ends_on(d.pop("ends_on", UNSET))

        auto_send = d.pop("auto_send", UNSET)

        runs_count = d.pop("runs_count", UNSET)

        def _parse_last_issued_on(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_issued_on_type_0 = datetime.date.fromisoformat(data)

                return last_issued_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        last_issued_on = _parse_last_issued_on(d.pop("last_issued_on", UNSET))

        def _parse_last_invoice_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_invoice_id_type_0 = UUID(data)

                return last_invoice_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        last_invoice_id = _parse_last_invoice_id(d.pop("last_invoice_id", UNSET))

        last_error = d.pop("last_error", UNSET)

        agency_recurring = cls(
            id=id,
            client_id=client_id,
            cadence=cadence,
            next_issue_on=next_issue_on,
            active=active,
            client_name=client_name,
            name=name,
            currency=currency,
            lines=lines,
            notes=notes,
            reference=reference,
            ends_on=ends_on,
            auto_send=auto_send,
            runs_count=runs_count,
            last_issued_on=last_issued_on,
            last_invoice_id=last_invoice_id,
            last_error=last_error,
        )

        agency_recurring.additional_properties = d
        return agency_recurring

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
