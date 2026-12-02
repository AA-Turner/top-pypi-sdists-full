from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_collaborator_role import SiteCollaboratorRole
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCollaboratorCreate")


@_attrs_define
class SiteCollaboratorCreate:
    """
    Attributes:
        email (str): The person to share with. An address with no account here is invited in the same call and the grant
            is returned `pending` — see the endpoint description.
        role (SiteCollaboratorRole): What a collaborator may do on the site they were granted. `viewer` reads it;
            `editor` adds the day-to-day work (deploys, cache, plugins, staging); `manager` adds the structural and
            destructive operations (restore, domain, SSL, DNS). No level includes deleting the site or seeing what the owner
            pays for it — a collaborator cannot delete the thing they were lent, and billing is never theirs.
        reason (str): Why they are being given this site. Required rather than optional: an optional reason is one
            nobody fills in, and the audit value of the record collapses to *"somebody granted somebody something once"*.
        expires_at (datetime.datetime | None | Unset): Optional automatic end. Null means until revoked. A time in the
            past is refused with `expiry_in_the_past` rather than silently creating a dead grant.
    """

    email: str
    role: SiteCollaboratorRole
    reason: str
    expires_at: datetime.datetime | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        role = self.role.value

        reason = self.reason

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "email": email,
                "role": role,
                "reason": reason,
            }
        )
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        email = d.pop("email")

        role = SiteCollaboratorRole(d.pop("role"))

        reason = d.pop("reason")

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

        site_collaborator_create = cls(
            email=email,
            role=role,
            reason=reason,
            expires_at=expires_at,
        )

        return site_collaborator_create
