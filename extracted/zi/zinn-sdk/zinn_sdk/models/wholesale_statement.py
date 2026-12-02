from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.wholesale_statement_status import WholesaleStatementStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.wholesale_statement_line import WholesaleStatementLine


T = TypeVar("T", bound="WholesaleStatement")


@_attrs_define
class WholesaleStatement:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        period_start (datetime.date):
        period_end (datetime.date):
        currency (str):
        status (WholesaleStatementStatus): `needs_review` means at least one line could not be priced. It is the one
            state that must not become an invoice — an under-priced bill looks exactly like a correct one and nobody
            disputes being charged too little.
        subtotal_minor (int):
        unpriced_lines (int):
        line_count (int):
        generated_at (datetime.datetime):
        invoice_id (None | Unset | UUID):
        lines (list[WholesaleStatementLine] | Unset):
    """

    id: UUID
    period_start: datetime.date
    period_end: datetime.date
    currency: str
    status: WholesaleStatementStatus
    subtotal_minor: int
    unpriced_lines: int
    line_count: int
    generated_at: datetime.datetime
    invoice_id: None | Unset | UUID = UNSET
    lines: list[WholesaleStatementLine] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        currency = self.currency

        status = self.status.value

        subtotal_minor = self.subtotal_minor

        unpriced_lines = self.unpriced_lines

        line_count = self.line_count

        generated_at = self.generated_at.isoformat()

        invoice_id: None | str | Unset
        if isinstance(self.invoice_id, Unset):
            invoice_id = UNSET
        elif isinstance(self.invoice_id, UUID):
            invoice_id = str(self.invoice_id)
        else:
            invoice_id = self.invoice_id

        lines: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.lines, Unset):
            lines = []
            for lines_item_data in self.lines:
                lines_item = lines_item_data.to_dict()
                lines.append(lines_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "period_start": period_start,
                "period_end": period_end,
                "currency": currency,
                "status": status,
                "subtotal_minor": subtotal_minor,
                "unpriced_lines": unpriced_lines,
                "line_count": line_count,
                "generated_at": generated_at,
            }
        )
        if invoice_id is not UNSET:
            field_dict["invoice_id"] = invoice_id
        if lines is not UNSET:
            field_dict["lines"] = lines

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.wholesale_statement_line import WholesaleStatementLine  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        period_start = datetime.date.fromisoformat(d.pop("period_start"))

        period_end = datetime.date.fromisoformat(d.pop("period_end"))

        currency = d.pop("currency")

        status = WholesaleStatementStatus(d.pop("status"))

        subtotal_minor = d.pop("subtotal_minor")

        unpriced_lines = d.pop("unpriced_lines")

        line_count = d.pop("line_count")

        generated_at = datetime.datetime.fromisoformat(d.pop("generated_at"))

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

        _lines = d.pop("lines", UNSET)
        lines: list[WholesaleStatementLine] | Unset = UNSET
        if _lines is not UNSET:
            lines = []
            for lines_item_data in _lines:
                lines_item = WholesaleStatementLine.from_dict(lines_item_data)

                lines.append(lines_item)

        wholesale_statement = cls(
            id=id,
            period_start=period_start,
            period_end=period_end,
            currency=currency,
            status=status,
            subtotal_minor=subtotal_minor,
            unpriced_lines=unpriced_lines,
            line_count=line_count,
            generated_at=generated_at,
            invoice_id=invoice_id,
            lines=lines,
        )

        wholesale_statement.additional_properties = d
        return wholesale_statement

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
