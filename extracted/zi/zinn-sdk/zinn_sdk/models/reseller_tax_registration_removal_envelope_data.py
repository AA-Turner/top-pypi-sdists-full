from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_tax_registration_removal_envelope_data_outcome import (
    ResellerTaxRegistrationRemovalEnvelopeDataOutcome,
)

T = TypeVar("T", bound="ResellerTaxRegistrationRemovalEnvelopeData")


@_attrs_define
class ResellerTaxRegistrationRemovalEnvelopeData:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        outcome (ResellerTaxRegistrationRemovalEnvelopeDataOutcome): `deleted` for a registration that had not started;
            `ended` for one that had, where the row is kept because issued invoices reference it.
    """

    id: UUID
    outcome: ResellerTaxRegistrationRemovalEnvelopeDataOutcome
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        outcome = self.outcome.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "outcome": outcome,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        outcome = ResellerTaxRegistrationRemovalEnvelopeDataOutcome(d.pop("outcome"))

        reseller_tax_registration_removal_envelope_data = cls(
            id=id,
            outcome=outcome,
        )

        reseller_tax_registration_removal_envelope_data.additional_properties = d
        return reseller_tax_registration_removal_envelope_data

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
