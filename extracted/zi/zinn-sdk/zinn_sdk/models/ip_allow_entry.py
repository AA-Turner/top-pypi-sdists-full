from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ip_allow_entry_scope import IpAllowEntryScope
from ..types import UNSET, Unset

T = TypeVar("T", bound="IpAllowEntry")


@_attrs_define
class IpAllowEntry:
    """One entry in an IP allow-list (#1493). The same shape on all three lists - staff infrastructure, staff site access,
    and a customer's own - because they share one validator and one reconciler.

        Attributes:
            id (UUID):
            scope (IpAllowEntryScope):
            cidr (str): Canonical CIDR. A bare address is stored as a host network (`/32`, or `/128` for IPv6) so one column
                answers both "is this a range" and "does it contain X". Example: 203.0.113.0/24.
            label (str): Required. An unlabelled range is one nobody dares remove, which is how a list grows until it stops
                being a control.
            enabled (bool):
            expired (bool): Computed server-side. Two surfaces deriving "is this still in force?" from a raw timestamp is
                two implementations of one decision, and they disagree on the boundary second.
            in_force (bool): enabled AND not expired - the only field that decides anything.
            created_by (str): Audit ref of whoever added it (`user:<id>` / `apikey:<id>`).
            created_at (datetime.datetime):
            expires_at (datetime.datetime | None | Unset): null = permanent. An expired entry is NOT deleted - it stays
                visible and greyed so an operator can see what lapsed and re-add it.
    """

    id: UUID
    scope: IpAllowEntryScope
    cidr: str
    label: str
    enabled: bool
    expired: bool
    in_force: bool
    created_by: str
    created_at: datetime.datetime
    expires_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        scope = self.scope.value

        cidr = self.cidr

        label = self.label

        enabled = self.enabled

        expired = self.expired

        in_force = self.in_force

        created_by = self.created_by

        created_at = self.created_at.isoformat()

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "scope": scope,
                "cidr": cidr,
                "label": label,
                "enabled": enabled,
                "expired": expired,
                "in_force": in_force,
                "created_by": created_by,
                "created_at": created_at,
            }
        )
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        scope = IpAllowEntryScope(d.pop("scope"))

        cidr = d.pop("cidr")

        label = d.pop("label")

        enabled = d.pop("enabled")

        expired = d.pop("expired")

        in_force = d.pop("in_force")

        created_by = d.pop("created_by")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        ip_allow_entry = cls(
            id=id,
            scope=scope,
            cidr=cidr,
            label=label,
            enabled=enabled,
            expired=expired,
            in_force=in_force,
            created_by=created_by,
            created_at=created_at,
            expires_at=expires_at,
        )

        ip_allow_entry.additional_properties = d
        return ip_allow_entry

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
