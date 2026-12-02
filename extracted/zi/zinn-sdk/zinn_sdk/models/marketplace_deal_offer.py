from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_deal_offer_can_item import MarketplaceDealOfferCanItem
from ..models.marketplace_deal_offer_made_by_side import MarketplaceDealOfferMadeBySide
from ..models.marketplace_deal_offer_state import MarketplaceDealOfferState
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceDealOffer")


@_attrs_define
class MarketplaceDealOffer:
    """s1014 L69 (docs/1068 §8, Q13) — one offer or counter-offer in a buyer org's negotiation. `amount_minor` is integer
    minor units of `currency` (the listing's own; never converted). `terms` is the maker's words (Class B). `state`
    reads `expired` as soon as `expires_at` passes, even before the expiry timer relabels the row. `can` lists what the
    reader may do now. Nothing here moves money.

        Attributes:
            id (UUID):
            thread_id (UUID):
            parent_id (None | UUID):
            buyer_org_id (UUID):
            made_by_side (MarketplaceDealOfferMadeBySide):
            amount_minor (int):
            currency (str):
            terms (str):
            state (MarketplaceDealOfferState):
            expires_at (datetime.datetime):
            decided_at (datetime.datetime | None):
            created_at (datetime.datetime):
            can (list[MarketplaceDealOfferCanItem]):
            loi_available (bool):
            buyer_org_name (str | Unset): Seller's view only.
    """

    id: UUID
    thread_id: UUID
    parent_id: None | UUID
    buyer_org_id: UUID
    made_by_side: MarketplaceDealOfferMadeBySide
    amount_minor: int
    currency: str
    terms: str
    state: MarketplaceDealOfferState
    expires_at: datetime.datetime
    decided_at: datetime.datetime | None
    created_at: datetime.datetime
    can: list[MarketplaceDealOfferCanItem]
    loi_available: bool
    buyer_org_name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        thread_id = str(self.thread_id)

        parent_id: None | str
        if isinstance(self.parent_id, UUID):
            parent_id = str(self.parent_id)
        else:
            parent_id = self.parent_id

        buyer_org_id = str(self.buyer_org_id)

        made_by_side = self.made_by_side.value

        amount_minor = self.amount_minor

        currency = self.currency

        terms = self.terms

        state = self.state.value

        expires_at = self.expires_at.isoformat()

        decided_at: None | str
        if isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        created_at = self.created_at.isoformat()

        can = []
        for can_item_data in self.can:
            can_item = can_item_data.value
            can.append(can_item)

        loi_available = self.loi_available

        buyer_org_name = self.buyer_org_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "thread_id": thread_id,
                "parent_id": parent_id,
                "buyer_org_id": buyer_org_id,
                "made_by_side": made_by_side,
                "amount_minor": amount_minor,
                "currency": currency,
                "terms": terms,
                "state": state,
                "expires_at": expires_at,
                "decided_at": decided_at,
                "created_at": created_at,
                "can": can,
                "loi_available": loi_available,
            }
        )
        if buyer_org_name is not UNSET:
            field_dict["buyer_org_name"] = buyer_org_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        thread_id = UUID(d.pop("thread_id"))

        def _parse_parent_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                parent_id_type_0 = UUID(data)

                return parent_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        parent_id = _parse_parent_id(d.pop("parent_id"))

        buyer_org_id = UUID(d.pop("buyer_org_id"))

        made_by_side = MarketplaceDealOfferMadeBySide(d.pop("made_by_side"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        terms = d.pop("terms")

        state = MarketplaceDealOfferState(d.pop("state"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        def _parse_decided_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        decided_at = _parse_decided_at(d.pop("decided_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        can = []
        _can = d.pop("can")
        for can_item_data in _can:
            can_item = MarketplaceDealOfferCanItem(can_item_data)

            can.append(can_item)

        loi_available = d.pop("loi_available")

        buyer_org_name = d.pop("buyer_org_name", UNSET)

        marketplace_deal_offer = cls(
            id=id,
            thread_id=thread_id,
            parent_id=parent_id,
            buyer_org_id=buyer_org_id,
            made_by_side=made_by_side,
            amount_minor=amount_minor,
            currency=currency,
            terms=terms,
            state=state,
            expires_at=expires_at,
            decided_at=decided_at,
            created_at=created_at,
            can=can,
            loi_available=loi_available,
            buyer_org_name=buyer_org_name,
        )

        marketplace_deal_offer.additional_properties = d
        return marketplace_deal_offer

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
