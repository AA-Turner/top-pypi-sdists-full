from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.licence_seat_state import LicenceSeatState
from ..types import UNSET, Unset

T = TypeVar("T", bound="LicenceSeat")


@_attrs_define
class LicenceSeat:
    """One individually-numbered licence. ⛔ **The serial value is in Vault and never here.** `vault_ref` is a path; `label`
    exists so this list is readable without reading a secret, which is what stops "show me the pool" from becoming a
    reason to fetch credentials.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            label (str): Human tag, e.g. `elite-2026-07-a`. Unique within a product.
            vault_ref (str): Vault path holding the serial value. A **pointer**, never a value.
            tier (str): e.g. `web_host_elite`. A 1-worker licence must not be handed to a 32-core box.
            state (LicenceSeatState): `releasing` is owned but unusable: the licence is still bound to a retired box's IP
                and a human must clear the Locked IP at the vendor before it can activate anywhere else. It exists precisely so
                that outstanding manual action stays visible instead of being assumed away (docs/47 §8).
            bound_ip (str): What the vendor locked the licence to — the field a release must clear.
            notes (str):
            worker_id (None | Unset | UUID): The host this serial is recorded against; null when unassigned.
            expires_at (datetime.datetime | None | Unset):
            assigned_at (datetime.datetime | None | Unset):
            released_at (datetime.datetime | None | Unset):
    """

    id: UUID
    label: str
    vault_ref: str
    tier: str
    state: LicenceSeatState
    bound_ip: str
    notes: str
    worker_id: None | Unset | UUID = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET
    assigned_at: datetime.datetime | None | Unset = UNSET
    released_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        label = self.label

        vault_ref = self.vault_ref

        tier = self.tier

        state = self.state.value

        bound_ip = self.bound_ip

        notes = self.notes

        worker_id: None | str | Unset
        if isinstance(self.worker_id, Unset):
            worker_id = UNSET
        elif isinstance(self.worker_id, UUID):
            worker_id = str(self.worker_id)
        else:
            worker_id = self.worker_id

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        assigned_at: None | str | Unset
        if isinstance(self.assigned_at, Unset):
            assigned_at = UNSET
        elif isinstance(self.assigned_at, datetime.datetime):
            assigned_at = self.assigned_at.isoformat()
        else:
            assigned_at = self.assigned_at

        released_at: None | str | Unset
        if isinstance(self.released_at, Unset):
            released_at = UNSET
        elif isinstance(self.released_at, datetime.datetime):
            released_at = self.released_at.isoformat()
        else:
            released_at = self.released_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "label": label,
                "vault_ref": vault_ref,
                "tier": tier,
                "state": state,
                "bound_ip": bound_ip,
                "notes": notes,
            }
        )
        if worker_id is not UNSET:
            field_dict["worker_id"] = worker_id
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at
        if assigned_at is not UNSET:
            field_dict["assigned_at"] = assigned_at
        if released_at is not UNSET:
            field_dict["released_at"] = released_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        label = d.pop("label")

        vault_ref = d.pop("vault_ref")

        tier = d.pop("tier")

        state = LicenceSeatState(d.pop("state"))

        bound_ip = d.pop("bound_ip")

        notes = d.pop("notes")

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

        def _parse_assigned_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                assigned_at_type_0 = datetime.datetime.fromisoformat(data)

                return assigned_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        assigned_at = _parse_assigned_at(d.pop("assigned_at", UNSET))

        def _parse_released_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                released_at_type_0 = datetime.datetime.fromisoformat(data)

                return released_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        released_at = _parse_released_at(d.pop("released_at", UNSET))

        licence_seat = cls(
            id=id,
            label=label,
            vault_ref=vault_ref,
            tier=tier,
            state=state,
            bound_ip=bound_ip,
            notes=notes,
            worker_id=worker_id,
            expires_at=expires_at,
            assigned_at=assigned_at,
            released_at=released_at,
        )

        licence_seat.additional_properties = d
        return licence_seat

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
