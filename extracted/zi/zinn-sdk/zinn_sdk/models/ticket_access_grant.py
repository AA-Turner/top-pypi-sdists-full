from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TicketAccessGrant")


@_attrs_define
class TicketAccessGrant:
    """One "give support access" consent — ONE site, ONE ticket. Holds no secret: staff open the site with a one-click
    login minted at the moment of use.

        Attributes:
            id (UUID):
            site_id (UUID):
            site_domain (str):
            created_at (datetime.datetime):
            expires_at (datetime.datetime):
            revoked_at (datetime.datetime | None):
            revoked_reason (str): `customer` (withdrawn), `ticket_closed`, or empty while not revoked.
            active (bool): Usable now — not withdrawn, not expired, and the ticket is not closed.
            use_count (int): How many times support opened the site with it.
            last_used_at (datetime.datetime | None):
            can_open_wp (bool | Unset): Staff view only: active AND the site is a serving WordPress site, so "Open site as
                support" can run.
    """

    id: UUID
    site_id: UUID
    site_domain: str
    created_at: datetime.datetime
    expires_at: datetime.datetime
    revoked_at: datetime.datetime | None
    revoked_reason: str
    active: bool
    use_count: int
    last_used_at: datetime.datetime | None
    can_open_wp: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        site_domain = self.site_domain

        created_at = self.created_at.isoformat()

        expires_at = self.expires_at.isoformat()

        revoked_at: None | str
        if isinstance(self.revoked_at, datetime.datetime):
            revoked_at = self.revoked_at.isoformat()
        else:
            revoked_at = self.revoked_at

        revoked_reason = self.revoked_reason

        active = self.active

        use_count = self.use_count

        last_used_at: None | str
        if isinstance(self.last_used_at, datetime.datetime):
            last_used_at = self.last_used_at.isoformat()
        else:
            last_used_at = self.last_used_at

        can_open_wp = self.can_open_wp

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "site_domain": site_domain,
                "created_at": created_at,
                "expires_at": expires_at,
                "revoked_at": revoked_at,
                "revoked_reason": revoked_reason,
                "active": active,
                "use_count": use_count,
                "last_used_at": last_used_at,
            }
        )
        if can_open_wp is not UNSET:
            field_dict["can_open_wp"] = can_open_wp

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        site_domain = d.pop("site_domain")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        def _parse_revoked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_at_type_0 = datetime.datetime.fromisoformat(data)

                return revoked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        revoked_at = _parse_revoked_at(d.pop("revoked_at"))

        revoked_reason = d.pop("revoked_reason")

        active = d.pop("active")

        use_count = d.pop("use_count")

        def _parse_last_used_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_used_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_used_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_used_at = _parse_last_used_at(d.pop("last_used_at"))

        can_open_wp = d.pop("can_open_wp", UNSET)

        ticket_access_grant = cls(
            id=id,
            site_id=site_id,
            site_domain=site_domain,
            created_at=created_at,
            expires_at=expires_at,
            revoked_at=revoked_at,
            revoked_reason=revoked_reason,
            active=active,
            use_count=use_count,
            last_used_at=last_used_at,
            can_open_wp=can_open_wp,
        )

        ticket_access_grant.additional_properties = d
        return ticket_access_grant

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
