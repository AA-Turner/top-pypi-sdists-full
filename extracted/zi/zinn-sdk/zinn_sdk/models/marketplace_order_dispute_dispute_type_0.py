from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_order_dispute_dispute_type_0_outcome_type_1 import (
    MarketplaceOrderDisputeDisputeType0OutcomeType1,
)
from ..models.marketplace_order_dispute_dispute_type_0_outcome_type_2_type_1 import (
    MarketplaceOrderDisputeDisputeType0OutcomeType2Type1,
)
from ..models.marketplace_order_dispute_dispute_type_0_outcome_type_3_type_1 import (
    MarketplaceOrderDisputeDisputeType0OutcomeType3Type1,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceOrderDisputeDisputeType0")


@_attrs_define
class MarketplaceOrderDisputeDisputeType0:
    """
    Attributes:
        reason (str):
        raised_at (datetime.datetime):
        outcome (MarketplaceOrderDisputeDisputeType0OutcomeType1 | MarketplaceOrderDisputeDisputeType0OutcomeType2Type1
            | MarketplaceOrderDisputeDisputeType0OutcomeType3Type1 | None):
        note (str):
        resolved_at (datetime.datetime | None):
        credit_minor (int | None | Unset): s1014 L22 — what went back to the buyer's account credit (refund_credit
            only).
        credit_currency (None | str | Unset):
    """

    reason: str
    raised_at: datetime.datetime
    outcome: (
        MarketplaceOrderDisputeDisputeType0OutcomeType1
        | MarketplaceOrderDisputeDisputeType0OutcomeType2Type1
        | MarketplaceOrderDisputeDisputeType0OutcomeType3Type1
        | None
    )
    note: str
    resolved_at: datetime.datetime | None
    credit_minor: int | None | Unset = UNSET
    credit_currency: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason

        raised_at = self.raised_at.isoformat()

        outcome: None | str
        if isinstance(self.outcome, MarketplaceOrderDisputeDisputeType0OutcomeType1):
            outcome = self.outcome.value
        elif isinstance(self.outcome, MarketplaceOrderDisputeDisputeType0OutcomeType2Type1):
            outcome = self.outcome.value
        elif isinstance(self.outcome, MarketplaceOrderDisputeDisputeType0OutcomeType3Type1):
            outcome = self.outcome.value
        else:
            outcome = self.outcome

        note = self.note

        resolved_at: None | str
        if isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        credit_minor: int | None | Unset
        if isinstance(self.credit_minor, Unset):
            credit_minor = UNSET
        else:
            credit_minor = self.credit_minor

        credit_currency: None | str | Unset
        if isinstance(self.credit_currency, Unset):
            credit_currency = UNSET
        else:
            credit_currency = self.credit_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "reason": reason,
                "raised_at": raised_at,
                "outcome": outcome,
                "note": note,
                "resolved_at": resolved_at,
            }
        )
        if credit_minor is not UNSET:
            field_dict["credit_minor"] = credit_minor
        if credit_currency is not UNSET:
            field_dict["credit_currency"] = credit_currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = d.pop("reason")

        raised_at = datetime.datetime.fromisoformat(d.pop("raised_at"))

        def _parse_outcome(
            data: object,
        ) -> (
            MarketplaceOrderDisputeDisputeType0OutcomeType1
            | MarketplaceOrderDisputeDisputeType0OutcomeType2Type1
            | MarketplaceOrderDisputeDisputeType0OutcomeType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                outcome_type_1 = MarketplaceOrderDisputeDisputeType0OutcomeType1(data)

                return outcome_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                outcome_type_2_type_1 = MarketplaceOrderDisputeDisputeType0OutcomeType2Type1(data)

                return outcome_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                outcome_type_3_type_1 = MarketplaceOrderDisputeDisputeType0OutcomeType3Type1(data)

                return outcome_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                MarketplaceOrderDisputeDisputeType0OutcomeType1
                | MarketplaceOrderDisputeDisputeType0OutcomeType2Type1
                | MarketplaceOrderDisputeDisputeType0OutcomeType3Type1
                | None,
                data,
            )

        outcome = _parse_outcome(d.pop("outcome"))

        note = d.pop("note")

        def _parse_resolved_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        resolved_at = _parse_resolved_at(d.pop("resolved_at"))

        def _parse_credit_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        credit_minor = _parse_credit_minor(d.pop("credit_minor", UNSET))

        def _parse_credit_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        credit_currency = _parse_credit_currency(d.pop("credit_currency", UNSET))

        marketplace_order_dispute_dispute_type_0 = cls(
            reason=reason,
            raised_at=raised_at,
            outcome=outcome,
            note=note,
            resolved_at=resolved_at,
            credit_minor=credit_minor,
            credit_currency=credit_currency,
        )

        marketplace_order_dispute_dispute_type_0.additional_properties = d
        return marketplace_order_dispute_dispute_type_0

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
