from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_shield_placement_guard_item_basis import AdsShieldPlacementGuardItemBasis
from ..models.ads_shield_placement_guard_item_platform import AdsShieldPlacementGuardItemPlatform
from ..models.ads_shield_placement_guard_item_skipped import AdsShieldPlacementGuardItemSkipped

T = TypeVar("T", bound="AdsShieldPlacementGuardItem")


@_attrs_define
class AdsShieldPlacementGuardItem:
    """
    Attributes:
        connection_id (UUID):
        platform (AdsShieldPlacementGuardItemPlatform): PLACEGUARD2: the network the pass ran on.
        skipped (AdsShieldPlacementGuardItemSkipped): `vendorNotGranted` = Meta refused the per-publisher read: our Meta
            app lacks the `brand_safety_third_party_partners` capability, so nothing could be listed.
        listed (int): Meta only: publishers put on the connection's Zinn-held block list in the pass (nothing is sent to
            Meta).
        unexcludable (int): Microsoft only: spending placements with no website URL (an app) — Microsoft excludes
            websites only.
        basis (AdsShieldPlacementGuardItemBasis): `first_party` = only conversions on the actions that stand for the
            customer's real outcomes count as a result (a platform conversion alone protects nothing); `platform` = no such
            mapping, the network's conversions are what there is.
        first_batch (bool): Nobody has decided a placement exclusion yet (every proposal waits for a person, even on
            autopilot), or proposals of a za-N18 class nobody on this connection has decided yet are waiting for a person.
            Each class is unlocked only by a decision on that class: apps, YouTube, Performance Max account-level, and each
            junk class (children's channels, parked sites, made-for-ads sites) separately.
        tracking_hold (bool): The tracking-truth check holds the account: every proposal waits for a person.
        junk (int): Junk-class placements proposed in the pass.
        collided (int): Placements that are the customer's own site or brand — never excluded.
        checked_at (datetime.datetime | None):
    """

    connection_id: UUID
    platform: AdsShieldPlacementGuardItemPlatform
    skipped: AdsShieldPlacementGuardItemSkipped
    listed: int
    unexcludable: int
    basis: AdsShieldPlacementGuardItemBasis
    first_batch: bool
    tracking_hold: bool
    junk: int
    collided: int
    checked_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        platform = self.platform.value

        skipped = self.skipped.value

        listed = self.listed

        unexcludable = self.unexcludable

        basis = self.basis.value

        first_batch = self.first_batch

        tracking_hold = self.tracking_hold

        junk = self.junk

        collided = self.collided

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "platform": platform,
                "skipped": skipped,
                "listed": listed,
                "unexcludable": unexcludable,
                "basis": basis,
                "first_batch": first_batch,
                "tracking_hold": tracking_hold,
                "junk": junk,
                "collided": collided,
                "checked_at": checked_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        platform = AdsShieldPlacementGuardItemPlatform(d.pop("platform"))

        skipped = AdsShieldPlacementGuardItemSkipped(d.pop("skipped"))

        listed = d.pop("listed")

        unexcludable = d.pop("unexcludable")

        basis = AdsShieldPlacementGuardItemBasis(d.pop("basis"))

        first_batch = d.pop("first_batch")

        tracking_hold = d.pop("tracking_hold")

        junk = d.pop("junk")

        collided = d.pop("collided")

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        ads_shield_placement_guard_item = cls(
            connection_id=connection_id,
            platform=platform,
            skipped=skipped,
            listed=listed,
            unexcludable=unexcludable,
            basis=basis,
            first_batch=first_batch,
            tracking_hold=tracking_hold,
            junk=junk,
            collided=collided,
            checked_at=checked_at,
        )

        ads_shield_placement_guard_item.additional_properties = d
        return ads_shield_placement_guard_item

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
