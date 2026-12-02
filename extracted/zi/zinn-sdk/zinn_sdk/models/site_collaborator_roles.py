from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_collaborator_roles_items_item import SiteCollaboratorRolesItemsItem


T = TypeVar("T", bound="SiteCollaboratorRoles")


@_attrs_define
class SiteCollaboratorRoles:
    """
    Attributes:
        items (list[SiteCollaboratorRolesItemsItem]):
        collaborator_role_seeded (bool): Whether the `site_collaborator` organisation role exists in this deployment.
            See the endpoint description: it separates an empty answer from a blind one.
    """

    items: list[SiteCollaboratorRolesItemsItem]
    collaborator_role_seeded: bool

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        collaborator_role_seeded = self.collaborator_role_seeded

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "items": items,
                "collaborator_role_seeded": collaborator_role_seeded,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_collaborator_roles_items_item import SiteCollaboratorRolesItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SiteCollaboratorRolesItemsItem.from_dict(items_item_data)

            items.append(items_item)

        collaborator_role_seeded = d.pop("collaborator_role_seeded")

        site_collaborator_roles = cls(
            items=items,
            collaborator_role_seeded=collaborator_role_seeded,
        )

        return site_collaborator_roles
