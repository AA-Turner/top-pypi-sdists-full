from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.record_ads_shield_claim_outcome_body_outcome import RecordAdsShieldClaimOutcomeBodyOutcome
from ..types import UNSET, Unset

T = TypeVar("T", bound="RecordAdsShieldClaimOutcomeBody")


@_attrs_define
class RecordAdsShieldClaimOutcomeBody:
    """
    Attributes:
        outcome (RecordAdsShieldClaimOutcomeBodyOutcome):
        org_id (UUID | Unset):
        credited_minor (int | None | Unset): Required when `outcome` is `credited`; minor units of the pack's currency.
        currency (str | Unset): Only used when neither the pack nor its ad account has a currency yet; 422 when it
            differs from the pack's (Google credits in the account's currency).
    """

    outcome: RecordAdsShieldClaimOutcomeBodyOutcome
    org_id: UUID | Unset = UNSET
    credited_minor: int | None | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome.value

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        credited_minor: int | None | Unset
        if isinstance(self.credited_minor, Unset):
            credited_minor = UNSET
        else:
            credited_minor = self.credited_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "outcome": outcome,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if credited_minor is not UNSET:
            field_dict["credited_minor"] = credited_minor
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        outcome = RecordAdsShieldClaimOutcomeBodyOutcome(d.pop("outcome"))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        def _parse_credited_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        credited_minor = _parse_credited_minor(d.pop("credited_minor", UNSET))

        currency = d.pop("currency", UNSET)

        record_ads_shield_claim_outcome_body = cls(
            outcome=outcome,
            org_id=org_id,
            credited_minor=credited_minor,
            currency=currency,
        )

        record_ads_shield_claim_outcome_body.additional_properties = d
        return record_ads_shield_claim_outcome_body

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
