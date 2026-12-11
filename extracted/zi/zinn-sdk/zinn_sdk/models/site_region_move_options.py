from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_region_move_options_blocked_reason import SiteRegionMoveOptionsBlockedReason

if TYPE_CHECKING:
    from ..models.region_move_fee import RegionMoveFee
    from ..models.site_region_move import SiteRegionMove
    from ..models.site_region_move_options_estimate_type_0 import SiteRegionMoveOptionsEstimateType0
    from ..models.site_region_move_options_move_back_type_0 import SiteRegionMoveOptionsMoveBackType0
    from ..models.site_region_move_options_regions_item import SiteRegionMoveOptionsRegionsItem


T = TypeVar("T", bound="SiteRegionMoveOptions")


@_attrs_define
class SiteRegionMoveOptions:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        current_region (str): The city code the site is in now.
        offered (bool): Whether region moves are sold to this account.
        blocked_reason (SiteRegionMoveOptionsBlockedReason): Why no move can start now. `dns_elsewhere` is no longer
            returned (ANS-056): a site whose DNS is held elsewhere moves, see `customer_dns`; the value stays in the enum
            for older clients. `on_own_server`: the site is on, or moving to or back from, the customer's own server; a city
            move is not offered there (the site's own-server card carries the story), and a start answers `422` (like
            `not_on_fleet`). Only a region move (a `customer_request` job) is ever returned as `active_move`; any other open
            job blocks a start with `move_in_progress` but is not shown.
        customer_dns (bool): ANS-056: the site's DNS is held outside Zinn®, so a move will ask the customer to change
            ONE record (shown as the move's `dns_record`). The new copy is built first; the site is frozen and switched only
            once public DNS answers the new box (checked every 5 minutes, for up to 7 days; after that the move ends and
            nothing changed).
        regions (list[SiteRegionMoveOptionsRegionsItem]):
        active_move (None | SiteRegionMove):
        move_back (None | SiteRegionMoveOptionsMoveBackType0): The last move can be taken back to `region` until
            `until`; null = none.
        estimate (None | SiteRegionMoveOptionsEstimateType0): The MEASURED move time, from click to serving in the new
            city: the median and p90 in minutes over the newest finished moves, re-measured on every staff save of the
            switch. null while fewer than three moves have finished.
        fee (RegionMoveFee): What the NEXT move of this site costs (P4-037), shown before the click. One move per site
            every 12 months is free; then the `region_move` price row (USD 19.99, converted to the account currency), NET of
            tax. A reseller's client is never charged: the reseller pays at wholesale on its statement (`payer: reseller`,
            no amount shown).
    """

    site_id: UUID
    current_region: str
    offered: bool
    blocked_reason: SiteRegionMoveOptionsBlockedReason
    customer_dns: bool
    regions: list[SiteRegionMoveOptionsRegionsItem]
    active_move: None | SiteRegionMove
    move_back: None | SiteRegionMoveOptionsMoveBackType0
    estimate: None | SiteRegionMoveOptionsEstimateType0
    fee: RegionMoveFee
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_region_move import SiteRegionMove  # noqa: PLC0415
        from ..models.site_region_move_options_estimate_type_0 import SiteRegionMoveOptionsEstimateType0  # noqa: PLC0415
        from ..models.site_region_move_options_move_back_type_0 import SiteRegionMoveOptionsMoveBackType0  # noqa: PLC0415

        site_id = str(self.site_id)

        current_region = self.current_region

        offered = self.offered

        blocked_reason = self.blocked_reason.value

        customer_dns = self.customer_dns

        regions = []
        for regions_item_data in self.regions:
            regions_item = regions_item_data.to_dict()
            regions.append(regions_item)

        active_move: dict[str, Any] | None
        if isinstance(self.active_move, SiteRegionMove):
            active_move = self.active_move.to_dict()
        else:
            active_move = self.active_move

        move_back: dict[str, Any] | None
        if isinstance(self.move_back, SiteRegionMoveOptionsMoveBackType0):
            move_back = self.move_back.to_dict()
        else:
            move_back = self.move_back

        estimate: dict[str, Any] | None
        if isinstance(self.estimate, SiteRegionMoveOptionsEstimateType0):
            estimate = self.estimate.to_dict()
        else:
            estimate = self.estimate

        fee = self.fee.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "current_region": current_region,
                "offered": offered,
                "blocked_reason": blocked_reason,
                "customer_dns": customer_dns,
                "regions": regions,
                "active_move": active_move,
                "move_back": move_back,
                "estimate": estimate,
                "fee": fee,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.region_move_fee import RegionMoveFee  # noqa: PLC0415
        from ..models.site_region_move import SiteRegionMove  # noqa: PLC0415
        from ..models.site_region_move_options_estimate_type_0 import SiteRegionMoveOptionsEstimateType0  # noqa: PLC0415
        from ..models.site_region_move_options_move_back_type_0 import SiteRegionMoveOptionsMoveBackType0  # noqa: PLC0415
        from ..models.site_region_move_options_regions_item import SiteRegionMoveOptionsRegionsItem  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        current_region = d.pop("current_region")

        offered = d.pop("offered")

        blocked_reason = SiteRegionMoveOptionsBlockedReason(d.pop("blocked_reason"))

        customer_dns = d.pop("customer_dns")

        regions = []
        _regions = d.pop("regions")
        for regions_item_data in _regions:
            regions_item = SiteRegionMoveOptionsRegionsItem.from_dict(regions_item_data)

            regions.append(regions_item)

        def _parse_active_move(data: object) -> None | SiteRegionMove:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                active_move_type_1 = SiteRegionMove.from_dict(data)

                return active_move_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteRegionMove, data)

        active_move = _parse_active_move(d.pop("active_move"))

        def _parse_move_back(data: object) -> None | SiteRegionMoveOptionsMoveBackType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                move_back_type_0 = SiteRegionMoveOptionsMoveBackType0.from_dict(data)

                return move_back_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteRegionMoveOptionsMoveBackType0, data)

        move_back = _parse_move_back(d.pop("move_back"))

        def _parse_estimate(data: object) -> None | SiteRegionMoveOptionsEstimateType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                estimate_type_0 = SiteRegionMoveOptionsEstimateType0.from_dict(data)

                return estimate_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteRegionMoveOptionsEstimateType0, data)

        estimate = _parse_estimate(d.pop("estimate"))

        fee = RegionMoveFee.from_dict(d.pop("fee"))

        site_region_move_options = cls(
            site_id=site_id,
            current_region=current_region,
            offered=offered,
            blocked_reason=blocked_reason,
            customer_dns=customer_dns,
            regions=regions,
            active_move=active_move,
            move_back=move_back,
            estimate=estimate,
            fee=fee,
        )

        site_region_move_options.additional_properties = d
        return site_region_move_options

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
