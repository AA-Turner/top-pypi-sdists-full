from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.licence_seat_update_state import LicenceSeatUpdateState
from ..types import UNSET, Unset

T = TypeVar("T", bound="LicenceSeatUpdate")


@_attrs_define
class LicenceSeatUpdate:
    """At least one field is required. Assigning a seat requires the `worker_id` it is assigned to; moving one to `free`
    clears its worker and bound IP, because "the Locked IP has been cleared at the vendor" is the entire meaning of that
    transition.

        Attributes:
            state (LicenceSeatUpdateState | Unset):
            worker_id (None | Unset | UUID):
            bound_ip (str | Unset):
            vault_ref (str | Unset): Correctable, because a mistyped path was otherwise permanent — the only remedy was to
                retire the serial and register a new one, discarding the assignment history the register exists to keep. Still
                only ever a PATH; the value it points at never appears in a request or a response.
            tier (str | Unset):
            expires_at (datetime.datetime | None | Unset):
            notes (str | Unset):
    """

    state: LicenceSeatUpdateState | Unset = UNSET
    worker_id: None | Unset | UUID = UNSET
    bound_ip: str | Unset = UNSET
    vault_ref: str | Unset = UNSET
    tier: str | Unset = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET
    notes: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state.value

        worker_id: None | str | Unset
        if isinstance(self.worker_id, Unset):
            worker_id = UNSET
        elif isinstance(self.worker_id, UUID):
            worker_id = str(self.worker_id)
        else:
            worker_id = self.worker_id

        bound_ip = self.bound_ip

        vault_ref = self.vault_ref

        tier = self.tier

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if state is not UNSET:
            field_dict["state"] = state
        if worker_id is not UNSET:
            field_dict["worker_id"] = worker_id
        if bound_ip is not UNSET:
            field_dict["bound_ip"] = bound_ip
        if vault_ref is not UNSET:
            field_dict["vault_ref"] = vault_ref
        if tier is not UNSET:
            field_dict["tier"] = tier
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at
        if notes is not UNSET:
            field_dict["notes"] = notes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _state = d.pop("state", UNSET)
        state: LicenceSeatUpdateState | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = LicenceSeatUpdateState(_state)

        def _parse_worker_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                worker_id_type_1 = UUID(data)

                return worker_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        worker_id = _parse_worker_id(d.pop("worker_id", UNSET))

        bound_ip = d.pop("bound_ip", UNSET)

        vault_ref = d.pop("vault_ref", UNSET)

        tier = d.pop("tier", UNSET)

        def _parse_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        expires_at = _parse_expires_at(d.pop("expires_at", UNSET))

        notes = d.pop("notes", UNSET)

        licence_seat_update = cls(
            state=state,
            worker_id=worker_id,
            bound_ip=bound_ip,
            vault_ref=vault_ref,
            tier=tier,
            expires_at=expires_at,
            notes=notes,
        )

        licence_seat_update.additional_properties = d
        return licence_seat_update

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
