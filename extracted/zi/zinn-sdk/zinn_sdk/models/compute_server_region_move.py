from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.compute_server_region_move_blocked_reason import ComputeServerRegionMoveBlockedReason
from ..models.compute_server_region_move_carry import ComputeServerRegionMoveCarry

if TYPE_CHECKING:
    from ..models.compute_server_region_move_cities_item import ComputeServerRegionMoveCitiesItem


T = TypeVar("T", bound="ComputeServerRegionMove")


@_attrs_define
class ComputeServerRegionMove:
    """
    Attributes:
        server_id (UUID):
        current_location (str): The Zinn® location id the server is in now.
        current_city (str): The city the server is in now, `""` when we have no city for it.
        carry (ComputeServerRegionMoveCarry): How the server's snapshot reaches another city at its supplier: rebuilt in
            any city, copied into the target city first, or not at all (no move).
        offered (bool): Whether this account may start a move now.
        blocked_reason (ComputeServerRegionMoveBlockedReason):
        cities (list[ComputeServerRegionMoveCitiesItem]):
        current_addresses (list[str]): The server's public addresses now; every one changes in a move.
        addresses_change (bool): Always `true`; a rebuilt server gets addresses from the target city.
        old_server_hold_days (int): Days the old server is kept, stopped, after a move.
    """

    server_id: UUID
    current_location: str
    current_city: str
    carry: ComputeServerRegionMoveCarry
    offered: bool
    blocked_reason: ComputeServerRegionMoveBlockedReason
    cities: list[ComputeServerRegionMoveCitiesItem]
    current_addresses: list[str]
    addresses_change: bool
    old_server_hold_days: int

    def to_dict(self) -> dict[str, Any]:
        server_id = str(self.server_id)

        current_location = self.current_location

        current_city = self.current_city

        carry = self.carry.value

        offered = self.offered

        blocked_reason = self.blocked_reason.value

        cities = []
        for cities_item_data in self.cities:
            cities_item = cities_item_data.to_dict()
            cities.append(cities_item)

        current_addresses = self.current_addresses

        addresses_change = self.addresses_change

        old_server_hold_days = self.old_server_hold_days

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "server_id": server_id,
                "current_location": current_location,
                "current_city": current_city,
                "carry": carry,
                "offered": offered,
                "blocked_reason": blocked_reason,
                "cities": cities,
                "current_addresses": current_addresses,
                "addresses_change": addresses_change,
                "old_server_hold_days": old_server_hold_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_region_move_cities_item import ComputeServerRegionMoveCitiesItem  # noqa: PLC0415

        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        current_location = d.pop("current_location")

        current_city = d.pop("current_city")

        carry = ComputeServerRegionMoveCarry(d.pop("carry"))

        offered = d.pop("offered")

        blocked_reason = ComputeServerRegionMoveBlockedReason(d.pop("blocked_reason"))

        cities = []
        _cities = d.pop("cities")
        for cities_item_data in _cities:
            cities_item = ComputeServerRegionMoveCitiesItem.from_dict(cities_item_data)

            cities.append(cities_item)

        current_addresses = cast(list[str], d.pop("current_addresses"))

        addresses_change = d.pop("addresses_change")

        old_server_hold_days = d.pop("old_server_hold_days")

        compute_server_region_move = cls(
            server_id=server_id,
            current_location=current_location,
            current_city=current_city,
            carry=carry,
            offered=offered,
            blocked_reason=blocked_reason,
            cities=cities,
            current_addresses=current_addresses,
            addresses_change=addresses_change,
            old_server_hold_days=old_server_hold_days,
        )

        return compute_server_region_move
