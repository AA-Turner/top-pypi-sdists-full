from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_trial_customer_status import AdminTrialCustomerStatus
from ..models.trial_activity_state import TrialActivityState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminTrialCustomer")


@_attrs_define
class AdminTrialCustomer:
    """
    Attributes:
        trial_id (UUID):
        org_id (UUID):
        customer (str):
        offer (str):
        offer_code (str):
        status (AdminTrialCustomerStatus):
        started_at (datetime.datetime):
        ends_at (datetime.datetime):
        state (TrialActivityState): `site_built` = a site answers but only on a preview address we operate; `activated`
            = a site is live on the customer's OWN domain (owner ruling 1108#19, 2026-11-08).
        done (list[str]):
        test (bool):
        product_line (None | str | Unset):
        activated_at (datetime.datetime | None | Unset):
        late_converted_at (datetime.datetime | None | Unset):
        last_seen_at (datetime.datetime | None | Unset):
    """

    trial_id: UUID
    org_id: UUID
    customer: str
    offer: str
    offer_code: str
    status: AdminTrialCustomerStatus
    started_at: datetime.datetime
    ends_at: datetime.datetime
    state: TrialActivityState
    done: list[str]
    test: bool
    product_line: None | str | Unset = UNSET
    activated_at: datetime.datetime | None | Unset = UNSET
    late_converted_at: datetime.datetime | None | Unset = UNSET
    last_seen_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        trial_id = str(self.trial_id)

        org_id = str(self.org_id)

        customer = self.customer

        offer = self.offer

        offer_code = self.offer_code

        status = self.status.value

        started_at = self.started_at.isoformat()

        ends_at = self.ends_at.isoformat()

        state = self.state.value

        done = self.done

        test = self.test

        product_line: None | str | Unset
        if isinstance(self.product_line, Unset):
            product_line = UNSET
        else:
            product_line = self.product_line

        activated_at: None | str | Unset
        if isinstance(self.activated_at, Unset):
            activated_at = UNSET
        elif isinstance(self.activated_at, datetime.datetime):
            activated_at = self.activated_at.isoformat()
        else:
            activated_at = self.activated_at

        late_converted_at: None | str | Unset
        if isinstance(self.late_converted_at, Unset):
            late_converted_at = UNSET
        elif isinstance(self.late_converted_at, datetime.datetime):
            late_converted_at = self.late_converted_at.isoformat()
        else:
            late_converted_at = self.late_converted_at

        last_seen_at: None | str | Unset
        if isinstance(self.last_seen_at, Unset):
            last_seen_at = UNSET
        elif isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "trial_id": trial_id,
                "org_id": org_id,
                "customer": customer,
                "offer": offer,
                "offer_code": offer_code,
                "status": status,
                "started_at": started_at,
                "ends_at": ends_at,
                "state": state,
                "done": done,
                "test": test,
            }
        )
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if activated_at is not UNSET:
            field_dict["activated_at"] = activated_at
        if late_converted_at is not UNSET:
            field_dict["late_converted_at"] = late_converted_at
        if last_seen_at is not UNSET:
            field_dict["last_seen_at"] = last_seen_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        trial_id = UUID(d.pop("trial_id"))

        org_id = UUID(d.pop("org_id"))

        customer = d.pop("customer")

        offer = d.pop("offer")

        offer_code = d.pop("offer_code")

        status = AdminTrialCustomerStatus(d.pop("status"))

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        ends_at = datetime.datetime.fromisoformat(d.pop("ends_at"))

        state = TrialActivityState(d.pop("state"))

        done = cast(list[str], d.pop("done"))

        test = d.pop("test")

        def _parse_product_line(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        product_line = _parse_product_line(d.pop("product_line", UNSET))

        def _parse_activated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                activated_at_type_0 = datetime.datetime.fromisoformat(data)

                return activated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        activated_at = _parse_activated_at(d.pop("activated_at", UNSET))

        def _parse_late_converted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                late_converted_at_type_0 = datetime.datetime.fromisoformat(data)

                return late_converted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        late_converted_at = _parse_late_converted_at(d.pop("late_converted_at", UNSET))

        def _parse_last_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at", UNSET))

        admin_trial_customer = cls(
            trial_id=trial_id,
            org_id=org_id,
            customer=customer,
            offer=offer,
            offer_code=offer_code,
            status=status,
            started_at=started_at,
            ends_at=ends_at,
            state=state,
            done=done,
            test=test,
            product_line=product_line,
            activated_at=activated_at,
            late_converted_at=late_converted_at,
            last_seen_at=last_seen_at,
        )

        admin_trial_customer.additional_properties = d
        return admin_trial_customer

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
