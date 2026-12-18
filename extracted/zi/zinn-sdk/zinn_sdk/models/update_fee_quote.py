from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.update_fee_quote_line_kind import UpdateFeeQuoteLineKind

T = TypeVar("T", bound="UpdateFeeQuote")


@_attrs_define
class UpdateFeeQuote:
    """DOMAINFEE: our price for one registry-charged nameserver change on this domain. Money is integer minor units + an
    ISO currency code; both are `null` when `applies` is false.

        Attributes:
            domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            fqdn (str):
            applies (bool):
            amount_minor (int | None):
            currency (None | str):
            line_kind (UpdateFeeQuoteLineKind): The cart line kind that buys it.
    """

    domain_id: UUID
    fqdn: str
    applies: bool
    amount_minor: int | None
    currency: None | str
    line_kind: UpdateFeeQuoteLineKind
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = str(self.domain_id)

        fqdn = self.fqdn

        applies = self.applies

        amount_minor: int | None
        amount_minor = self.amount_minor

        currency: None | str
        currency = self.currency

        line_kind = self.line_kind.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain_id": domain_id,
                "fqdn": fqdn,
                "applies": applies,
                "amount_minor": amount_minor,
                "currency": currency,
                "line_kind": line_kind,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain_id = UUID(d.pop("domain_id"))

        fqdn = d.pop("fqdn")

        applies = d.pop("applies")

        def _parse_amount_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor"))

        def _parse_currency(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        currency = _parse_currency(d.pop("currency"))

        line_kind = UpdateFeeQuoteLineKind(d.pop("line_kind"))

        update_fee_quote = cls(
            domain_id=domain_id,
            fqdn=fqdn,
            applies=applies,
            amount_minor=amount_minor,
            currency=currency,
            line_kind=line_kind,
        )

        update_fee_quote.additional_properties = d
        return update_fee_quote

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
