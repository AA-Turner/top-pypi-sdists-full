from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.restore_quote_line_kind import RestoreQuoteLineKind

T = TypeVar("T", bound="RestoreQuote")


@_attrs_define
class RestoreQuote:
    """What it costs to restore one lapsed domain from the registry's redemption period, or why it cannot be restored.
    Money is integer minor units + an ISO currency code; both are `null` when `restorable` is false, because a figure
    that cannot be honoured is worse than none.

        Attributes:
            domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            fqdn (str):
            restorable (bool):
            reason (None | str): Why not, when `restorable` is false. `NOT_IN_REDEMPTION` — the domain has not lapsed that
                far, so a renewal is what it needs. `NOT_PRICED` — the registry has no redemption product, or we hold no price
                for it in this currency.
            amount_minor (int | None):
            currency (None | str):
            line_kind (RestoreQuoteLineKind): The cart line kind that buys it.
    """

    domain_id: UUID
    fqdn: str
    restorable: bool
    reason: None | str
    amount_minor: int | None
    currency: None | str
    line_kind: RestoreQuoteLineKind
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain_id = str(self.domain_id)

        fqdn = self.fqdn

        restorable = self.restorable

        reason: None | str
        reason = self.reason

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
                "restorable": restorable,
                "reason": reason,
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

        restorable = d.pop("restorable")

        def _parse_reason(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        reason = _parse_reason(d.pop("reason"))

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

        line_kind = RestoreQuoteLineKind(d.pop("line_kind"))

        restore_quote = cls(
            domain_id=domain_id,
            fqdn=fqdn,
            restorable=restorable,
            reason=reason,
            amount_minor=amount_minor,
            currency=currency,
            line_kind=line_kind,
        )

        restore_quote.additional_properties = d
        return restore_quote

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
