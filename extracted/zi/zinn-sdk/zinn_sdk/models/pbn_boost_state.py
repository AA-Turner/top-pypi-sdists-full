from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.pbn_boost_held import PbnBoostHeld
    from ..models.pbn_boost_offer import PbnBoostOffer
    from ..models.pbn_boost_sites import PbnBoostSites


T = TypeVar("T", bound="PbnBoostState")


@_attrs_define
class PbnBoostState:
    """
    Attributes:
        level (int): The level the sites run at now; 0 when none, or while the account is not in good standing.
        held_level (int):
        suspended (bool): A boost is held but not applied because the account is not in good standing.
        held (None | PbnBoostHeld):
        eligible (bool): The account has Footprint-Free sites or a plan.
        site_count (int): PBN sites the price is counted on.
        sites (PbnBoostSites):
        offers (list[PbnBoostOffer]):
    """

    level: int
    held_level: int
    suspended: bool
    held: None | PbnBoostHeld
    eligible: bool
    site_count: int
    sites: PbnBoostSites
    offers: list[PbnBoostOffer]

    def to_dict(self) -> dict[str, Any]:
        from ..models.pbn_boost_held import PbnBoostHeld  # noqa: PLC0415

        level = self.level

        held_level = self.held_level

        suspended = self.suspended

        held: dict[str, Any] | None
        if isinstance(self.held, PbnBoostHeld):
            held = self.held.to_dict()
        else:
            held = self.held

        eligible = self.eligible

        site_count = self.site_count

        sites = self.sites.to_dict()

        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "level": level,
                "held_level": held_level,
                "suspended": suspended,
                "held": held,
                "eligible": eligible,
                "site_count": site_count,
                "sites": sites,
                "offers": offers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pbn_boost_held import PbnBoostHeld  # noqa: PLC0415
        from ..models.pbn_boost_offer import PbnBoostOffer  # noqa: PLC0415
        from ..models.pbn_boost_sites import PbnBoostSites  # noqa: PLC0415

        d = dict(src_dict)
        level = d.pop("level")

        held_level = d.pop("held_level")

        suspended = d.pop("suspended")

        def _parse_held(data: object) -> None | PbnBoostHeld:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                held_type_0 = PbnBoostHeld.from_dict(data)

                return held_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PbnBoostHeld, data)

        held = _parse_held(d.pop("held"))

        eligible = d.pop("eligible")

        site_count = d.pop("site_count")

        sites = PbnBoostSites.from_dict(d.pop("sites"))

        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = PbnBoostOffer.from_dict(offers_item_data)

            offers.append(offers_item)

        pbn_boost_state = cls(
            level=level,
            held_level=held_level,
            suspended=suspended,
            held=held,
            eligible=eligible,
            site_count=site_count,
            sites=sites,
            offers=offers,
        )

        return pbn_boost_state
