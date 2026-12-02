from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_collaborator_role import SiteCollaboratorRole
from ..models.site_collaborator_status import SiteCollaboratorStatus

T = TypeVar("T", bound="SiteCollaborator")


@_attrs_define
class SiteCollaborator:
    """One person's access to one site. `active` and `status` are computed by the engine, never by the client: a clock skew
    between browser and server would otherwise show an "active" chip on a grant the engine has already stopped
    honouring.

        Attributes:
            id (UUID):
            site_id (UUID):
            user_id (None | UUID): The collaborator, once known. Null while the grant is `pending` — the address has been
                invited and has not accepted yet (whether or not it has an account).
            email (str):
            role (SiteCollaboratorRole): What a collaborator may do on the site they were granted. `viewer` reads it;
                `editor` adds the day-to-day work (deploys, cache, plugins, staging); `manager` adds the structural and
                destructive operations (restore, domain, SSL, DNS). No level includes deleting the site or seeing what the owner
                pays for it — a collaborator cannot delete the thing they were lent, and billing is never theirs.
            reason (str): Why this person was given this site. Required on creation, and returned here because a year later
                it is the only thing that can answer *"why does this person have my site?"*.
            granted_by (str): The audit ref of whoever granted it, `user:<id>`.
            created_at (datetime.datetime):
            expires_at (datetime.datetime | None): When the grant lapses on its own, or null for *until revoked*. Evaluated
                at read time, so it takes effect on the clock rather than when a sweep next runs.
            active (bool): Neither revoked nor past its expiry, as of this response.
            status (SiteCollaboratorStatus): `pending` — invited, waiting for the person to sign in as that address;
                `active` — in force now; `expired` — lapsed on its own end date; `revoked` — ended by the owner, the row kept
                for the audit question.
    """

    id: UUID
    site_id: UUID
    user_id: None | UUID
    email: str
    role: SiteCollaboratorRole
    reason: str
    granted_by: str
    created_at: datetime.datetime
    expires_at: datetime.datetime | None
    active: bool
    status: SiteCollaboratorStatus

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        user_id: None | str
        if isinstance(self.user_id, UUID):
            user_id = str(self.user_id)
        else:
            user_id = self.user_id

        email = self.email

        role = self.role.value

        reason = self.reason

        granted_by = self.granted_by

        created_at = self.created_at.isoformat()

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        active = self.active

        status = self.status.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "user_id": user_id,
                "email": email,
                "role": role,
                "reason": reason,
                "granted_by": granted_by,
                "created_at": created_at,
                "expires_at": expires_at,
                "active": active,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        def _parse_user_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                user_id_type_0 = UUID(data)

                return user_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        user_id = _parse_user_id(d.pop("user_id"))

        email = d.pop("email")

        role = SiteCollaboratorRole(d.pop("role"))

        reason = d.pop("reason")

        granted_by = d.pop("granted_by")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        active = d.pop("active")

        status = SiteCollaboratorStatus(d.pop("status"))

        site_collaborator = cls(
            id=id,
            site_id=site_id,
            user_id=user_id,
            email=email,
            role=role,
            reason=reason,
            granted_by=granted_by,
            created_at=created_at,
            expires_at=expires_at,
            active=active,
            status=status,
        )

        return site_collaborator
