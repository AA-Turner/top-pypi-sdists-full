from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_update_hold import AdminUpdateHold
    from ..models.admin_update_holds_rolled_back_item import AdminUpdateHoldsRolledBackItem


T = TypeVar("T", bound="AdminUpdateHolds")


@_attrs_define
class AdminUpdateHolds:
    """
    Attributes:
        fleet (list[AdminUpdateHold]):
        sites (list[AdminUpdateHold]):
        rolled_back (list[AdminUpdateHoldsRolledBackItem]):
    """

    fleet: list[AdminUpdateHold]
    sites: list[AdminUpdateHold]
    rolled_back: list[AdminUpdateHoldsRolledBackItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fleet = []
        for fleet_item_data in self.fleet:
            fleet_item = fleet_item_data.to_dict()
            fleet.append(fleet_item)

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        rolled_back = []
        for rolled_back_item_data in self.rolled_back:
            rolled_back_item = rolled_back_item_data.to_dict()
            rolled_back.append(rolled_back_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fleet": fleet,
                "sites": sites,
                "rolled_back": rolled_back,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_update_hold import AdminUpdateHold  # noqa: PLC0415
        from ..models.admin_update_holds_rolled_back_item import AdminUpdateHoldsRolledBackItem  # noqa: PLC0415

        d = dict(src_dict)
        fleet = []
        _fleet = d.pop("fleet")
        for fleet_item_data in _fleet:
            fleet_item = AdminUpdateHold.from_dict(fleet_item_data)

            fleet.append(fleet_item)

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = AdminUpdateHold.from_dict(sites_item_data)

            sites.append(sites_item)

        rolled_back = []
        _rolled_back = d.pop("rolled_back")
        for rolled_back_item_data in _rolled_back:
            rolled_back_item = AdminUpdateHoldsRolledBackItem.from_dict(rolled_back_item_data)

            rolled_back.append(rolled_back_item)

        admin_update_holds = cls(
            fleet=fleet,
            sites=sites,
            rolled_back=rolled_back,
        )

        admin_update_holds.additional_properties = d
        return admin_update_holds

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
