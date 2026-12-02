from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminCustomerTrialActivityTrialType0")


@_attrs_define
class AdminCustomerTrialActivityTrialType0:
    """
    Attributes:
        trial_id (UUID | Unset):
        offer (str | Unset):
        status (str | Unset):
        started_at (datetime.datetime | Unset):
        ends_at (datetime.datetime | Unset):
        activated_at (datetime.datetime | None | Unset):
        late_converted_at (datetime.datetime | None | Unset):
    """

    trial_id: UUID | Unset = UNSET
    offer: str | Unset = UNSET
    status: str | Unset = UNSET
    started_at: datetime.datetime | Unset = UNSET
    ends_at: datetime.datetime | Unset = UNSET
    activated_at: datetime.datetime | None | Unset = UNSET
    late_converted_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        trial_id: str | Unset = UNSET
        if not isinstance(self.trial_id, Unset):
            trial_id = str(self.trial_id)

        offer = self.offer

        status = self.status

        started_at: str | Unset = UNSET
        if not isinstance(self.started_at, Unset):
            started_at = self.started_at.isoformat()

        ends_at: str | Unset = UNSET
        if not isinstance(self.ends_at, Unset):
            ends_at = self.ends_at.isoformat()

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

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if trial_id is not UNSET:
            field_dict["trial_id"] = trial_id
        if offer is not UNSET:
            field_dict["offer"] = offer
        if status is not UNSET:
            field_dict["status"] = status
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if ends_at is not UNSET:
            field_dict["ends_at"] = ends_at
        if activated_at is not UNSET:
            field_dict["activated_at"] = activated_at
        if late_converted_at is not UNSET:
            field_dict["late_converted_at"] = late_converted_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _trial_id = d.pop("trial_id", UNSET)
        trial_id: UUID | Unset
        if isinstance(_trial_id, Unset):
            trial_id = UNSET
        else:
            trial_id = UUID(_trial_id)

        offer = d.pop("offer", UNSET)

        status = d.pop("status", UNSET)

        _started_at = d.pop("started_at", UNSET)
        started_at: datetime.datetime | Unset
        if isinstance(_started_at, Unset):
            started_at = UNSET
        else:
            started_at = datetime.datetime.fromisoformat(_started_at)

        _ends_at = d.pop("ends_at", UNSET)
        ends_at: datetime.datetime | Unset
        if isinstance(_ends_at, Unset):
            ends_at = UNSET
        else:
            ends_at = datetime.datetime.fromisoformat(_ends_at)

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

        admin_customer_trial_activity_trial_type_0 = cls(
            trial_id=trial_id,
            offer=offer,
            status=status,
            started_at=started_at,
            ends_at=ends_at,
            activated_at=activated_at,
            late_converted_at=late_converted_at,
        )

        admin_customer_trial_activity_trial_type_0.additional_properties = d
        return admin_customer_trial_activity_trial_type_0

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
