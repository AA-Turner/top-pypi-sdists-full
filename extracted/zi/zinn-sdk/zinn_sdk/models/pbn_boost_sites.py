from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="PbnBoostSites")


@_attrs_define
class PbnBoostSites:
    """
    Attributes:
        boosted (int): Active PBN sites whose server has room — they run at the boosted limits.
        waiting_for_room (int): Active PBN sites whose server is busy or unmeasured; they keep plan limits until it has
            room, and are counted in the price.
        not_on_our_servers (int): Sites on a server we do not run, which the boost cannot reach.
    """

    boosted: int
    waiting_for_room: int
    not_on_our_servers: int

    def to_dict(self) -> dict[str, Any]:
        boosted = self.boosted

        waiting_for_room = self.waiting_for_room

        not_on_our_servers = self.not_on_our_servers

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "boosted": boosted,
                "waiting_for_room": waiting_for_room,
                "not_on_our_servers": not_on_our_servers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        boosted = d.pop("boosted")

        waiting_for_room = d.pop("waiting_for_room")

        not_on_our_servers = d.pop("not_on_our_servers")

        pbn_boost_sites = cls(
            boosted=boosted,
            waiting_for_room=waiting_for_room,
            not_on_our_servers=not_on_our_servers,
        )

        return pbn_boost_sites
