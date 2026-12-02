from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_sender_list_managed_default_location import EmailMarketingSenderListManagedDefaultLocation
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_sender import EmailMarketingSender
    from ..models.email_marketing_sender_list_managed_locations_item import EmailMarketingSenderListManagedLocationsItem


T = TypeVar("T", bound="EmailMarketingSenderList")


@_attrs_define
class EmailMarketingSenderList:
    """
    Attributes:
        data (list[EmailMarketingSender]):
        pool_offered (bool | Unset): Whether `kind: pool` (Zinn® sending) may be connected. `false` for a white-labelled
            organisation (a reseller and its clients), which sends through its own server only, because a pool message names
            our relay in its headers.
        managed_offered (bool | Unset): Whether `kind: managed` (Zinn® managed delivery) may be connected now.
        managed_locations (list[EmailMarketingSenderListManagedLocationsItem] | Unset): Each data location the connect
            form offers, its provider, and whether its route is held (waiting for approval).
        managed_default_location (EmailMarketingSenderListManagedDefaultLocation | Unset): The location the billing
            country picks; null when managed delivery is not offered.
    """

    data: list[EmailMarketingSender]
    pool_offered: bool | Unset = UNSET
    managed_offered: bool | Unset = UNSET
    managed_locations: list[EmailMarketingSenderListManagedLocationsItem] | Unset = UNSET
    managed_default_location: EmailMarketingSenderListManagedDefaultLocation | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        pool_offered = self.pool_offered

        managed_offered = self.managed_offered

        managed_locations: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.managed_locations, Unset):
            managed_locations = []
            for managed_locations_item_data in self.managed_locations:
                managed_locations_item = managed_locations_item_data.to_dict()
                managed_locations.append(managed_locations_item)

        managed_default_location: str | Unset = UNSET
        if not isinstance(self.managed_default_location, Unset):
            managed_default_location = self.managed_default_location.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )
        if pool_offered is not UNSET:
            field_dict["pool_offered"] = pool_offered
        if managed_offered is not UNSET:
            field_dict["managed_offered"] = managed_offered
        if managed_locations is not UNSET:
            field_dict["managed_locations"] = managed_locations
        if managed_default_location is not UNSET:
            field_dict["managed_default_location"] = managed_default_location

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_sender import EmailMarketingSender  # noqa: PLC0415
        from ..models.email_marketing_sender_list_managed_locations_item import (
            EmailMarketingSenderListManagedLocationsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = EmailMarketingSender.from_dict(data_item_data)

            data.append(data_item)

        pool_offered = d.pop("pool_offered", UNSET)

        managed_offered = d.pop("managed_offered", UNSET)

        _managed_locations = d.pop("managed_locations", UNSET)
        managed_locations: list[EmailMarketingSenderListManagedLocationsItem] | Unset = UNSET
        if _managed_locations is not UNSET:
            managed_locations = []
            for managed_locations_item_data in _managed_locations:
                managed_locations_item = EmailMarketingSenderListManagedLocationsItem.from_dict(
                    managed_locations_item_data
                )

                managed_locations.append(managed_locations_item)

        _managed_default_location = d.pop("managed_default_location", UNSET)
        managed_default_location: EmailMarketingSenderListManagedDefaultLocation | Unset
        if isinstance(_managed_default_location, Unset):
            managed_default_location = UNSET
        else:
            managed_default_location = EmailMarketingSenderListManagedDefaultLocation(_managed_default_location)

        email_marketing_sender_list = cls(
            data=data,
            pool_offered=pool_offered,
            managed_offered=managed_offered,
            managed_locations=managed_locations,
            managed_default_location=managed_default_location,
        )

        email_marketing_sender_list.additional_properties = d
        return email_marketing_sender_list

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
