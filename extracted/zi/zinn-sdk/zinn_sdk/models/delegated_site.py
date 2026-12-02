from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.delegated_site_status import DelegatedSiteStatus
from ..models.site_collaborator_role import SiteCollaboratorRole

T = TypeVar("T", bound="DelegatedSite")


@_attrs_define
class DelegatedSite:
    """One site a person holds, as the delegated-access list reports it.

    Attributes:
        grant_id (UUID):
        site_id (UUID):
        site_name (str):
        primary_domain (str):
        role (SiteCollaboratorRole): What a collaborator may do on the site they were granted. `viewer` reads it;
            `editor` adds the day-to-day work (deploys, cache, plugins, staging); `manager` adds the structural and
            destructive operations (restore, domain, SSL, DNS). No level includes deleting the site or seeing what the owner
            pays for it — a collaborator cannot delete the thing they were lent, and billing is never theirs.
        status (DelegatedSiteStatus): The engine's word for this grant, never recomputed by a client.
        expires_at (datetime.datetime | None):
        created_at (datetime.datetime):
        last_used_at (datetime.datetime | None): The person's last request while this grant was live, to five minutes.
    """

    grant_id: UUID
    site_id: UUID
    site_name: str
    primary_domain: str
    role: SiteCollaboratorRole
    status: DelegatedSiteStatus
    expires_at: datetime.datetime | None
    created_at: datetime.datetime
    last_used_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        grant_id = str(self.grant_id)

        site_id = str(self.site_id)

        site_name = self.site_name

        primary_domain = self.primary_domain

        role = self.role.value

        status = self.status.value

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        created_at = self.created_at.isoformat()

        last_used_at: None | str
        if isinstance(self.last_used_at, datetime.datetime):
            last_used_at = self.last_used_at.isoformat()
        else:
            last_used_at = self.last_used_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "grant_id": grant_id,
                "site_id": site_id,
                "site_name": site_name,
                "primary_domain": primary_domain,
                "role": role,
                "status": status,
                "expires_at": expires_at,
                "created_at": created_at,
                "last_used_at": last_used_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        grant_id = UUID(d.pop("grant_id"))

        site_id = UUID(d.pop("site_id"))

        site_name = d.pop("site_name")

        primary_domain = d.pop("primary_domain")

        role = SiteCollaboratorRole(d.pop("role"))

        status = DelegatedSiteStatus(d.pop("status"))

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

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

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

        delegated_site = cls(
            grant_id=grant_id,
            site_id=site_id,
            site_name=site_name,
            primary_domain=primary_domain,
            role=role,
            status=status,
            expires_at=expires_at,
            created_at=created_at,
            last_used_at=last_used_at,
        )

        return delegated_site
