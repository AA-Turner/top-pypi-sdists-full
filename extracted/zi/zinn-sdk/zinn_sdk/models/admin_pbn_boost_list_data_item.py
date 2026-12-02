from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.pbn_boost_held import PbnBoostHeld
    from ..models.pbn_boost_sites import PbnBoostSites


T = TypeVar("T", bound="AdminPbnBoostListDataItem")


@_attrs_define
class AdminPbnBoostListDataItem:
    """
    Attributes:
        org_id (UUID):
        org_name (str):
        level (int):
        held (PbnBoostHeld):
        site_count (int):
        sites (PbnBoostSites):
    """

    org_id: UUID
    org_name: str
    level: int
    held: PbnBoostHeld
    site_count: int
    sites: PbnBoostSites

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        org_name = self.org_name

        level = self.level

        held = self.held.to_dict()

        site_count = self.site_count

        sites = self.sites.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "org_id": org_id,
                "org_name": org_name,
                "level": level,
                "held": held,
                "site_count": site_count,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pbn_boost_held import PbnBoostHeld  # noqa: PLC0415
        from ..models.pbn_boost_sites import PbnBoostSites  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        level = d.pop("level")

        held = PbnBoostHeld.from_dict(d.pop("held"))

        site_count = d.pop("site_count")

        sites = PbnBoostSites.from_dict(d.pop("sites"))

        admin_pbn_boost_list_data_item = cls(
            org_id=org_id,
            org_name=org_name,
            level=level,
            held=held,
            site_count=site_count,
            sites=sites,
        )

        return admin_pbn_boost_list_data_item
