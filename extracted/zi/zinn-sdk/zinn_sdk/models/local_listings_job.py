from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.local_listings_job_state import LocalListingsJobState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.local_listings_job_citations_item import LocalListingsJobCitationsItem
    from ..models.local_listings_job_nap import LocalListingsJobNap


T = TypeVar("T", bound="LocalListingsJob")


@_attrs_define
class LocalListingsJob:
    """
    Attributes:
        id (UUID):
        purchase_id (None | UUID): The bought pack; null for listings a plan includes.
        included_in_plan (bool): True for the listings an SEO Autopilot plan includes.
        site_host (str): The site a plan's listings are for; empty for a bought pack.
        pack_code (str):  Example: local_listings_25.
        directories (int):
        state (LocalListingsJobState):
        nap (LocalListingsJobNap):
        live_count (int):
        citations (list[LocalListingsJobCitationsItem]):
        held (bool):
        completion_date (None | str | Unset):
        ordered_at (datetime.datetime | None | Unset):
        live_at (datetime.datetime | None | Unset):
        created_at (datetime.datetime | None | Unset):
        org_id (UUID | Unset): Staff views only.
        hold_reason (str | Unset): Staff views only.
        automatic_orders (bool | Unset): Staff views only. False: a person places the order.
        started_by_hand (bool | Unset): Staff views only.
        order_number (str | Unset): Staff views only.
        may_order (bool | None | Unset): Staff views only. Whether the account is in good standing now; null when there
            is nothing to order.
    """

    id: UUID
    purchase_id: None | UUID
    included_in_plan: bool
    site_host: str
    pack_code: str
    directories: int
    state: LocalListingsJobState
    nap: LocalListingsJobNap
    live_count: int
    citations: list[LocalListingsJobCitationsItem]
    held: bool
    completion_date: None | str | Unset = UNSET
    ordered_at: datetime.datetime | None | Unset = UNSET
    live_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    org_id: UUID | Unset = UNSET
    hold_reason: str | Unset = UNSET
    automatic_orders: bool | Unset = UNSET
    started_by_hand: bool | Unset = UNSET
    order_number: str | Unset = UNSET
    may_order: bool | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        purchase_id: None | str
        if isinstance(self.purchase_id, UUID):
            purchase_id = str(self.purchase_id)
        else:
            purchase_id = self.purchase_id

        included_in_plan = self.included_in_plan

        site_host = self.site_host

        pack_code = self.pack_code

        directories = self.directories

        state = self.state.value

        nap = self.nap.to_dict()

        live_count = self.live_count

        citations = []
        for citations_item_data in self.citations:
            citations_item = citations_item_data.to_dict()
            citations.append(citations_item)

        held = self.held

        completion_date: None | str | Unset
        if isinstance(self.completion_date, Unset):
            completion_date = UNSET
        else:
            completion_date = self.completion_date

        ordered_at: None | str | Unset
        if isinstance(self.ordered_at, Unset):
            ordered_at = UNSET
        elif isinstance(self.ordered_at, datetime.datetime):
            ordered_at = self.ordered_at.isoformat()
        else:
            ordered_at = self.ordered_at

        live_at: None | str | Unset
        if isinstance(self.live_at, Unset):
            live_at = UNSET
        elif isinstance(self.live_at, datetime.datetime):
            live_at = self.live_at.isoformat()
        else:
            live_at = self.live_at

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        hold_reason = self.hold_reason

        automatic_orders = self.automatic_orders

        started_by_hand = self.started_by_hand

        order_number = self.order_number

        may_order: bool | None | Unset
        if isinstance(self.may_order, Unset):
            may_order = UNSET
        else:
            may_order = self.may_order

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "purchase_id": purchase_id,
                "included_in_plan": included_in_plan,
                "site_host": site_host,
                "pack_code": pack_code,
                "directories": directories,
                "state": state,
                "nap": nap,
                "live_count": live_count,
                "citations": citations,
                "held": held,
            }
        )
        if completion_date is not UNSET:
            field_dict["completion_date"] = completion_date
        if ordered_at is not UNSET:
            field_dict["ordered_at"] = ordered_at
        if live_at is not UNSET:
            field_dict["live_at"] = live_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if hold_reason is not UNSET:
            field_dict["hold_reason"] = hold_reason
        if automatic_orders is not UNSET:
            field_dict["automatic_orders"] = automatic_orders
        if started_by_hand is not UNSET:
            field_dict["started_by_hand"] = started_by_hand
        if order_number is not UNSET:
            field_dict["order_number"] = order_number
        if may_order is not UNSET:
            field_dict["may_order"] = may_order

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.local_listings_job_citations_item import LocalListingsJobCitationsItem  # noqa: PLC0415
        from ..models.local_listings_job_nap import LocalListingsJobNap  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        def _parse_purchase_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                purchase_id_type_0 = UUID(data)

                return purchase_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        purchase_id = _parse_purchase_id(d.pop("purchase_id"))

        included_in_plan = d.pop("included_in_plan")

        site_host = d.pop("site_host")

        pack_code = d.pop("pack_code")

        directories = d.pop("directories")

        state = LocalListingsJobState(d.pop("state"))

        nap = LocalListingsJobNap.from_dict(d.pop("nap"))

        live_count = d.pop("live_count")

        citations = []
        _citations = d.pop("citations")
        for citations_item_data in _citations:
            citations_item = LocalListingsJobCitationsItem.from_dict(citations_item_data)

            citations.append(citations_item)

        held = d.pop("held")

        def _parse_completion_date(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        completion_date = _parse_completion_date(d.pop("completion_date", UNSET))

        def _parse_ordered_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ordered_at_type_0 = datetime.datetime.fromisoformat(data)

                return ordered_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        ordered_at = _parse_ordered_at(d.pop("ordered_at", UNSET))

        def _parse_live_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                live_at_type_0 = datetime.datetime.fromisoformat(data)

                return live_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        live_at = _parse_live_at(d.pop("live_at", UNSET))

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        hold_reason = d.pop("hold_reason", UNSET)

        automatic_orders = d.pop("automatic_orders", UNSET)

        started_by_hand = d.pop("started_by_hand", UNSET)

        order_number = d.pop("order_number", UNSET)

        def _parse_may_order(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        may_order = _parse_may_order(d.pop("may_order", UNSET))

        local_listings_job = cls(
            id=id,
            purchase_id=purchase_id,
            included_in_plan=included_in_plan,
            site_host=site_host,
            pack_code=pack_code,
            directories=directories,
            state=state,
            nap=nap,
            live_count=live_count,
            citations=citations,
            held=held,
            completion_date=completion_date,
            ordered_at=ordered_at,
            live_at=live_at,
            created_at=created_at,
            org_id=org_id,
            hold_reason=hold_reason,
            automatic_orders=automatic_orders,
            started_by_hand=started_by_hand,
            order_number=order_number,
            may_order=may_order,
        )

        local_listings_job.additional_properties = d
        return local_listings_job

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
