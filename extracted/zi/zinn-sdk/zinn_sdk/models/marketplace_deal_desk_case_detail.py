from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_deal_desk_case_kind import MarketplaceDealDeskCaseKind
from ..models.marketplace_deal_desk_case_offer_state_type_1 import MarketplaceDealDeskCaseOfferStateType1
from ..models.marketplace_deal_desk_case_offer_state_type_2_type_1 import MarketplaceDealDeskCaseOfferStateType2Type1
from ..models.marketplace_deal_desk_case_offer_state_type_3_type_1 import MarketplaceDealDeskCaseOfferStateType3Type1
from ..models.marketplace_deal_desk_case_stage import MarketplaceDealDeskCaseStage

if TYPE_CHECKING:
    from ..models.marketplace_deal_desk_case_detail_notes_item import MarketplaceDealDeskCaseDetailNotesItem
    from ..models.marketplace_deal_desk_staff_member import MarketplaceDealDeskStaffMember


T = TypeVar("T", bound="MarketplaceDealDeskCaseDetail")


@_attrs_define
class MarketplaceDealDeskCaseDetail:
    """
    Attributes:
        id (UUID):
        kind (MarketplaceDealDeskCaseKind):
        extra_purchase_id (None | UUID):
        listing_id (UUID):
        listing_title (str):
        thread_id (None | UUID):
        seller_org_id (UUID):
        seller_org_name (str):
        buyer_org_id (None | UUID):
        buyer_org_name (None | str):
        currency (str):
        value_minor (int):
        value_usd_minor (int):
        stage (MarketplaceDealDeskCaseStage):
        offer_state (MarketplaceDealDeskCaseOfferStateType1 | MarketplaceDealDeskCaseOfferStateType2Type1 |
            MarketplaceDealDeskCaseOfferStateType3Type1 | None):
        assigned_to (MarketplaceDealDeskStaffMember | None):
        notes_count (int):
        opened_at (datetime.datetime):
        updated_at (datetime.datetime):
        stage_changed_at (datetime.datetime | None):
        closed_at (datetime.datetime | None):
        notes (list[MarketplaceDealDeskCaseDetailNotesItem]): Internal staff notes, newest first. Never shown to the
            parties.
    """

    id: UUID
    kind: MarketplaceDealDeskCaseKind
    extra_purchase_id: None | UUID
    listing_id: UUID
    listing_title: str
    thread_id: None | UUID
    seller_org_id: UUID
    seller_org_name: str
    buyer_org_id: None | UUID
    buyer_org_name: None | str
    currency: str
    value_minor: int
    value_usd_minor: int
    stage: MarketplaceDealDeskCaseStage
    offer_state: (
        MarketplaceDealDeskCaseOfferStateType1
        | MarketplaceDealDeskCaseOfferStateType2Type1
        | MarketplaceDealDeskCaseOfferStateType3Type1
        | None
    )
    assigned_to: MarketplaceDealDeskStaffMember | None
    notes_count: int
    opened_at: datetime.datetime
    updated_at: datetime.datetime
    stage_changed_at: datetime.datetime | None
    closed_at: datetime.datetime | None
    notes: list[MarketplaceDealDeskCaseDetailNotesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_deal_desk_staff_member import MarketplaceDealDeskStaffMember  # noqa: PLC0415

        id = str(self.id)

        kind = self.kind.value

        extra_purchase_id: None | str
        if isinstance(self.extra_purchase_id, UUID):
            extra_purchase_id = str(self.extra_purchase_id)
        else:
            extra_purchase_id = self.extra_purchase_id

        listing_id = str(self.listing_id)

        listing_title = self.listing_title

        thread_id: None | str
        if isinstance(self.thread_id, UUID):
            thread_id = str(self.thread_id)
        else:
            thread_id = self.thread_id

        seller_org_id = str(self.seller_org_id)

        seller_org_name = self.seller_org_name

        buyer_org_id: None | str
        if isinstance(self.buyer_org_id, UUID):
            buyer_org_id = str(self.buyer_org_id)
        else:
            buyer_org_id = self.buyer_org_id

        buyer_org_name: None | str
        buyer_org_name = self.buyer_org_name

        currency = self.currency

        value_minor = self.value_minor

        value_usd_minor = self.value_usd_minor

        stage = self.stage.value

        offer_state: None | str
        if isinstance(self.offer_state, MarketplaceDealDeskCaseOfferStateType1):
            offer_state = self.offer_state.value
        elif isinstance(self.offer_state, MarketplaceDealDeskCaseOfferStateType2Type1):
            offer_state = self.offer_state.value
        elif isinstance(self.offer_state, MarketplaceDealDeskCaseOfferStateType3Type1):
            offer_state = self.offer_state.value
        else:
            offer_state = self.offer_state

        assigned_to: dict[str, Any] | None
        if isinstance(self.assigned_to, MarketplaceDealDeskStaffMember):
            assigned_to = self.assigned_to.to_dict()
        else:
            assigned_to = self.assigned_to

        notes_count = self.notes_count

        opened_at = self.opened_at.isoformat()

        updated_at = self.updated_at.isoformat()

        stage_changed_at: None | str
        if isinstance(self.stage_changed_at, datetime.datetime):
            stage_changed_at = self.stage_changed_at.isoformat()
        else:
            stage_changed_at = self.stage_changed_at

        closed_at: None | str
        if isinstance(self.closed_at, datetime.datetime):
            closed_at = self.closed_at.isoformat()
        else:
            closed_at = self.closed_at

        notes = []
        for notes_item_data in self.notes:
            notes_item = notes_item_data.to_dict()
            notes.append(notes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "extra_purchase_id": extra_purchase_id,
                "listing_id": listing_id,
                "listing_title": listing_title,
                "thread_id": thread_id,
                "seller_org_id": seller_org_id,
                "seller_org_name": seller_org_name,
                "buyer_org_id": buyer_org_id,
                "buyer_org_name": buyer_org_name,
                "currency": currency,
                "value_minor": value_minor,
                "value_usd_minor": value_usd_minor,
                "stage": stage,
                "offer_state": offer_state,
                "assigned_to": assigned_to,
                "notes_count": notes_count,
                "opened_at": opened_at,
                "updated_at": updated_at,
                "stage_changed_at": stage_changed_at,
                "closed_at": closed_at,
                "notes": notes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_deal_desk_case_detail_notes_item import MarketplaceDealDeskCaseDetailNotesItem  # noqa: PLC0415
        from ..models.marketplace_deal_desk_staff_member import MarketplaceDealDeskStaffMember  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = MarketplaceDealDeskCaseKind(d.pop("kind"))

        def _parse_extra_purchase_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                extra_purchase_id_type_0 = UUID(data)

                return extra_purchase_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        extra_purchase_id = _parse_extra_purchase_id(d.pop("extra_purchase_id"))

        listing_id = UUID(d.pop("listing_id"))

        listing_title = d.pop("listing_title")

        def _parse_thread_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                thread_id_type_0 = UUID(data)

                return thread_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        thread_id = _parse_thread_id(d.pop("thread_id"))

        seller_org_id = UUID(d.pop("seller_org_id"))

        seller_org_name = d.pop("seller_org_name")

        def _parse_buyer_org_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                buyer_org_id_type_0 = UUID(data)

                return buyer_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        buyer_org_id = _parse_buyer_org_id(d.pop("buyer_org_id"))

        def _parse_buyer_org_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        buyer_org_name = _parse_buyer_org_name(d.pop("buyer_org_name"))

        currency = d.pop("currency")

        value_minor = d.pop("value_minor")

        value_usd_minor = d.pop("value_usd_minor")

        stage = MarketplaceDealDeskCaseStage(d.pop("stage"))

        def _parse_offer_state(
            data: object,
        ) -> (
            MarketplaceDealDeskCaseOfferStateType1
            | MarketplaceDealDeskCaseOfferStateType2Type1
            | MarketplaceDealDeskCaseOfferStateType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                offer_state_type_1 = MarketplaceDealDeskCaseOfferStateType1(data)

                return offer_state_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                offer_state_type_2_type_1 = MarketplaceDealDeskCaseOfferStateType2Type1(data)

                return offer_state_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                offer_state_type_3_type_1 = MarketplaceDealDeskCaseOfferStateType3Type1(data)

                return offer_state_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                MarketplaceDealDeskCaseOfferStateType1
                | MarketplaceDealDeskCaseOfferStateType2Type1
                | MarketplaceDealDeskCaseOfferStateType3Type1
                | None,
                data,
            )

        offer_state = _parse_offer_state(d.pop("offer_state"))

        def _parse_assigned_to(data: object) -> MarketplaceDealDeskStaffMember | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                assigned_to_type_0 = MarketplaceDealDeskStaffMember.from_dict(data)

                return assigned_to_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceDealDeskStaffMember | None, data)

        assigned_to = _parse_assigned_to(d.pop("assigned_to"))

        notes_count = d.pop("notes_count")

        opened_at = datetime.datetime.fromisoformat(d.pop("opened_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        def _parse_stage_changed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                stage_changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return stage_changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        stage_changed_at = _parse_stage_changed_at(d.pop("stage_changed_at"))

        def _parse_closed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                closed_at_type_0 = datetime.datetime.fromisoformat(data)

                return closed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        closed_at = _parse_closed_at(d.pop("closed_at"))

        notes = []
        _notes = d.pop("notes")
        for notes_item_data in _notes:
            notes_item = MarketplaceDealDeskCaseDetailNotesItem.from_dict(notes_item_data)

            notes.append(notes_item)

        marketplace_deal_desk_case_detail = cls(
            id=id,
            kind=kind,
            extra_purchase_id=extra_purchase_id,
            listing_id=listing_id,
            listing_title=listing_title,
            thread_id=thread_id,
            seller_org_id=seller_org_id,
            seller_org_name=seller_org_name,
            buyer_org_id=buyer_org_id,
            buyer_org_name=buyer_org_name,
            currency=currency,
            value_minor=value_minor,
            value_usd_minor=value_usd_minor,
            stage=stage,
            offer_state=offer_state,
            assigned_to=assigned_to,
            notes_count=notes_count,
            opened_at=opened_at,
            updated_at=updated_at,
            stage_changed_at=stage_changed_at,
            closed_at=closed_at,
            notes=notes,
        )

        marketplace_deal_desk_case_detail.additional_properties = d
        return marketplace_deal_desk_case_detail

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
