from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_collaborator_role import SiteCollaboratorRole

T = TypeVar("T", bound="SiteCollaboratorRolesItemsItem")


@_attrs_define
class SiteCollaboratorRolesItemsItem:
    """
    Attributes:
        key (SiteCollaboratorRole): What a collaborator may do on the site they were granted. `viewer` reads it;
            `editor` adds the day-to-day work (deploys, cache, plugins, staging); `manager` adds the structural and
            destructive operations (restore, domain, SSL, DNS). No level includes deleting the site or seeing what the owner
            pays for it — a collaborator cannot delete the thing they were lent, and billing is never theirs.
        label (str):
    """

    key: SiteCollaboratorRole
    label: str

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        label = self.label

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "label": label,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = SiteCollaboratorRole(d.pop("key"))

        label = d.pop("label")

        site_collaborator_roles_items_item = cls(
            key=key,
            label=label,
        )

        return site_collaborator_roles_items_item
