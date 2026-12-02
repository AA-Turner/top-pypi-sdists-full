from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.account_boost_offer import AccountBoostOffer
    from ..models.account_boost_site_counts import AccountBoostSiteCounts
    from ..models.pbn_boost_held import PbnBoostHeld
    from ..models.pbn_boost_sites import PbnBoostSites


T = TypeVar("T", bound="AccountBoostState")


@_attrs_define
class AccountBoostState:
    """
    Attributes:
        on_sale (bool): False until the owner approves the prices; nothing can be bought while false.
        level (int):
        held_level (int):
        suspended (bool):
        held (None | PbnBoostHeld):
        eligible (bool): The account has a site or plan on a boosted line.
        lines (list[str]): The boosted lines the account holds.
        site_count (int):
        site_counts (AccountBoostSiteCounts):
        sites (PbnBoostSites):
        offers (list[AccountBoostOffer]):
    """

    on_sale: bool
    level: int
    held_level: int
    suspended: bool
    held: None | PbnBoostHeld
    eligible: bool
    lines: list[str]
    site_count: int
    site_counts: AccountBoostSiteCounts
    sites: PbnBoostSites
    offers: list[AccountBoostOffer]

    def to_dict(self) -> dict[str, Any]:
        from ..models.pbn_boost_held import PbnBoostHeld  # noqa: PLC0415

        on_sale = self.on_sale

        level = self.level

        held_level = self.held_level

        suspended = self.suspended

        held: dict[str, Any] | None
        if isinstance(self.held, PbnBoostHeld):
            held = self.held.to_dict()
        else:
            held = self.held

        eligible = self.eligible

        lines = self.lines

        site_count = self.site_count

        site_counts = self.site_counts.to_dict()

        sites = self.sites.to_dict()

        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "on_sale": on_sale,
                "level": level,
                "held_level": held_level,
                "suspended": suspended,
                "held": held,
                "eligible": eligible,
                "lines": lines,
                "site_count": site_count,
                "site_counts": site_counts,
                "sites": sites,
                "offers": offers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.account_boost_offer import AccountBoostOffer  # noqa: PLC0415
        from ..models.account_boost_site_counts import AccountBoostSiteCounts  # noqa: PLC0415
        from ..models.pbn_boost_held import PbnBoostHeld  # noqa: PLC0415
        from ..models.pbn_boost_sites import PbnBoostSites  # noqa: PLC0415

        d = dict(src_dict)
        on_sale = d.pop("on_sale")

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

        lines = cast(list[str], d.pop("lines"))

        site_count = d.pop("site_count")

        site_counts = AccountBoostSiteCounts.from_dict(d.pop("site_counts"))

        sites = PbnBoostSites.from_dict(d.pop("sites"))

        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = AccountBoostOffer.from_dict(offers_item_data)

            offers.append(offers_item)

        account_boost_state = cls(
            on_sale=on_sale,
            level=level,
            held_level=held_level,
            suspended=suspended,
            held=held,
            eligible=eligible,
            lines=lines,
            site_count=site_count,
            site_counts=site_counts,
            sites=sites,
            offers=offers,
        )

        return account_boost_state
