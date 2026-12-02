from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_dispute_outcome_type_1 import MarketplaceDisputeOutcomeType1
from ..models.marketplace_dispute_outcome_type_2_type_1 import MarketplaceDisputeOutcomeType2Type1
from ..models.marketplace_dispute_outcome_type_3_type_1 import MarketplaceDisputeOutcomeType3Type1
from ..types import UNSET, Unset

T = TypeVar("T", bound="ResolveMarketplaceDisputeResponse200")


@_attrs_define
class ResolveMarketplaceDisputeResponse200:
    """
    Attributes:
        refund_minor (int | Unset): L66 (docs/82 §2-fx, §6) — what a refund returns: the buyer's charged amount ex-tax
            in `refund_currency`, never the USD payable.
        refund_currency (str | Unset):
        sale_id (UUID | Unset):
        listing_title (str | Unset):
        package_name (str | Unset):
        archetype (str | Unset):
        buyer_org_id (UUID | Unset):
        vendor_org_id (UUID | Unset):
        gross_minor (int | Unset):
        vendor_net_minor (int | Unset):
        currency (str | Unset):
        reason (str | Unset):
        raised_at (datetime.datetime | None | Unset):
        raised_by (str | Unset):
        previous_state (str | Unset):
        outcome (MarketplaceDisputeOutcomeType1 | MarketplaceDisputeOutcomeType2Type1 |
            MarketplaceDisputeOutcomeType3Type1 | None | Unset):
        note (str | Unset):
        resolved_at (datetime.datetime | None | Unset):
        resolved_by (str | Unset):
        state (str | Unset):
    """

    refund_minor: int | Unset = UNSET
    refund_currency: str | Unset = UNSET
    sale_id: UUID | Unset = UNSET
    listing_title: str | Unset = UNSET
    package_name: str | Unset = UNSET
    archetype: str | Unset = UNSET
    buyer_org_id: UUID | Unset = UNSET
    vendor_org_id: UUID | Unset = UNSET
    gross_minor: int | Unset = UNSET
    vendor_net_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    reason: str | Unset = UNSET
    raised_at: datetime.datetime | None | Unset = UNSET
    raised_by: str | Unset = UNSET
    previous_state: str | Unset = UNSET
    outcome: (
        MarketplaceDisputeOutcomeType1
        | MarketplaceDisputeOutcomeType2Type1
        | MarketplaceDisputeOutcomeType3Type1
        | None
        | Unset
    ) = UNSET
    note: str | Unset = UNSET
    resolved_at: datetime.datetime | None | Unset = UNSET
    resolved_by: str | Unset = UNSET
    state: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        refund_minor = self.refund_minor

        refund_currency = self.refund_currency

        sale_id: str | Unset = UNSET
        if not isinstance(self.sale_id, Unset):
            sale_id = str(self.sale_id)

        listing_title = self.listing_title

        package_name = self.package_name

        archetype = self.archetype

        buyer_org_id: str | Unset = UNSET
        if not isinstance(self.buyer_org_id, Unset):
            buyer_org_id = str(self.buyer_org_id)

        vendor_org_id: str | Unset = UNSET
        if not isinstance(self.vendor_org_id, Unset):
            vendor_org_id = str(self.vendor_org_id)

        gross_minor = self.gross_minor

        vendor_net_minor = self.vendor_net_minor

        currency = self.currency

        reason = self.reason

        raised_at: None | str | Unset
        if isinstance(self.raised_at, Unset):
            raised_at = UNSET
        elif isinstance(self.raised_at, datetime.datetime):
            raised_at = self.raised_at.isoformat()
        else:
            raised_at = self.raised_at

        raised_by = self.raised_by

        previous_state = self.previous_state

        outcome: None | str | Unset
        if isinstance(self.outcome, Unset):
            outcome = UNSET
        elif isinstance(self.outcome, MarketplaceDisputeOutcomeType1):
            outcome = self.outcome.value
        elif isinstance(self.outcome, MarketplaceDisputeOutcomeType2Type1):
            outcome = self.outcome.value
        elif isinstance(self.outcome, MarketplaceDisputeOutcomeType3Type1):
            outcome = self.outcome.value
        else:
            outcome = self.outcome

        note = self.note

        resolved_at: None | str | Unset
        if isinstance(self.resolved_at, Unset):
            resolved_at = UNSET
        elif isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        resolved_by = self.resolved_by

        state = self.state

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if refund_minor is not UNSET:
            field_dict["refund_minor"] = refund_minor
        if refund_currency is not UNSET:
            field_dict["refund_currency"] = refund_currency
        if sale_id is not UNSET:
            field_dict["sale_id"] = sale_id
        if listing_title is not UNSET:
            field_dict["listing_title"] = listing_title
        if package_name is not UNSET:
            field_dict["package_name"] = package_name
        if archetype is not UNSET:
            field_dict["archetype"] = archetype
        if buyer_org_id is not UNSET:
            field_dict["buyer_org_id"] = buyer_org_id
        if vendor_org_id is not UNSET:
            field_dict["vendor_org_id"] = vendor_org_id
        if gross_minor is not UNSET:
            field_dict["gross_minor"] = gross_minor
        if vendor_net_minor is not UNSET:
            field_dict["vendor_net_minor"] = vendor_net_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if reason is not UNSET:
            field_dict["reason"] = reason
        if raised_at is not UNSET:
            field_dict["raised_at"] = raised_at
        if raised_by is not UNSET:
            field_dict["raised_by"] = raised_by
        if previous_state is not UNSET:
            field_dict["previous_state"] = previous_state
        if outcome is not UNSET:
            field_dict["outcome"] = outcome
        if note is not UNSET:
            field_dict["note"] = note
        if resolved_at is not UNSET:
            field_dict["resolved_at"] = resolved_at
        if resolved_by is not UNSET:
            field_dict["resolved_by"] = resolved_by
        if state is not UNSET:
            field_dict["state"] = state

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        refund_minor = d.pop("refund_minor", UNSET)

        refund_currency = d.pop("refund_currency", UNSET)

        _sale_id = d.pop("sale_id", UNSET)
        sale_id: UUID | Unset
        if isinstance(_sale_id, Unset):
            sale_id = UNSET
        else:
            sale_id = UUID(_sale_id)

        listing_title = d.pop("listing_title", UNSET)

        package_name = d.pop("package_name", UNSET)

        archetype = d.pop("archetype", UNSET)

        _buyer_org_id = d.pop("buyer_org_id", UNSET)
        buyer_org_id: UUID | Unset
        if isinstance(_buyer_org_id, Unset):
            buyer_org_id = UNSET
        else:
            buyer_org_id = UUID(_buyer_org_id)

        _vendor_org_id = d.pop("vendor_org_id", UNSET)
        vendor_org_id: UUID | Unset
        if isinstance(_vendor_org_id, Unset):
            vendor_org_id = UNSET
        else:
            vendor_org_id = UUID(_vendor_org_id)

        gross_minor = d.pop("gross_minor", UNSET)

        vendor_net_minor = d.pop("vendor_net_minor", UNSET)

        currency = d.pop("currency", UNSET)

        reason = d.pop("reason", UNSET)

        def _parse_raised_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                raised_at_type_0 = datetime.datetime.fromisoformat(data)

                return raised_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        raised_at = _parse_raised_at(d.pop("raised_at", UNSET))

        raised_by = d.pop("raised_by", UNSET)

        previous_state = d.pop("previous_state", UNSET)

        def _parse_outcome(
            data: object,
        ) -> (
            MarketplaceDisputeOutcomeType1
            | MarketplaceDisputeOutcomeType2Type1
            | MarketplaceDisputeOutcomeType3Type1
            | None
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                outcome_type_1 = MarketplaceDisputeOutcomeType1(data)

                return outcome_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                outcome_type_2_type_1 = MarketplaceDisputeOutcomeType2Type1(data)

                return outcome_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                outcome_type_3_type_1 = MarketplaceDisputeOutcomeType3Type1(data)

                return outcome_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                MarketplaceDisputeOutcomeType1
                | MarketplaceDisputeOutcomeType2Type1
                | MarketplaceDisputeOutcomeType3Type1
                | None
                | Unset,
                data,
            )

        outcome = _parse_outcome(d.pop("outcome", UNSET))

        note = d.pop("note", UNSET)

        def _parse_resolved_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        resolved_at = _parse_resolved_at(d.pop("resolved_at", UNSET))

        resolved_by = d.pop("resolved_by", UNSET)

        state = d.pop("state", UNSET)

        resolve_marketplace_dispute_response_200 = cls(
            refund_minor=refund_minor,
            refund_currency=refund_currency,
            sale_id=sale_id,
            listing_title=listing_title,
            package_name=package_name,
            archetype=archetype,
            buyer_org_id=buyer_org_id,
            vendor_org_id=vendor_org_id,
            gross_minor=gross_minor,
            vendor_net_minor=vendor_net_minor,
            currency=currency,
            reason=reason,
            raised_at=raised_at,
            raised_by=raised_by,
            previous_state=previous_state,
            outcome=outcome,
            note=note,
            resolved_at=resolved_at,
            resolved_by=resolved_by,
            state=state,
        )

        resolve_marketplace_dispute_response_200.additional_properties = d
        return resolve_marketplace_dispute_response_200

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
