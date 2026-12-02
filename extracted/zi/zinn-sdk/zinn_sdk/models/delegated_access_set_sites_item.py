from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_collaborator_role import SiteCollaboratorRole

T = TypeVar("T", bound="DelegatedAccessSetSitesItem")


@_attrs_define
class DelegatedAccessSetSitesItem:
    """
    Attributes:
        site_id (UUID):
        role (SiteCollaboratorRole): What a collaborator may do on the site they were granted. `viewer` reads it;
            `editor` adds the day-to-day work (deploys, cache, plugins, staging); `manager` adds the structural and
            destructive operations (restore, domain, SSL, DNS). No level includes deleting the site or seeing what the owner
            pays for it — a collaborator cannot delete the thing they were lent, and billing is never theirs.
    """

    site_id: UUID
    role: SiteCollaboratorRole

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        role = self.role.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "role": role,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        role = SiteCollaboratorRole(d.pop("role"))

        delegated_access_set_sites_item = cls(
            site_id=site_id,
            role=role,
        )

        return delegated_access_set_sites_item
