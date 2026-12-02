from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_payout_rail_payout_mode import MarketplacePayoutRailPayoutMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePayoutRail")


@_attrs_define
class MarketplacePayoutRail:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        code (str):
        name (str):
        minimum_minor (int): Below this a balance rolls over rather than being sent. ⛔ Zero is meaningful and is account
            credit's real value: money that never leaves the platform costs nothing to issue, so there is no floor below
            which sending is uneconomic.
        active (bool):
        fee_note (str | Unset): What the seller is told BEFORE they choose this rail (docs/82 §7). A fee discovered on
            the statement is a support ticket.
        payout_mode (MarketplacePayoutRailPayoutMode | Unset): ⛔⛔ Whether a HUMAN sends this rail's payouts. ⚖️ The
            owner's 2026-08-28 ruling put driverless rails live as staff-operated; measured on production 2026-09-06 four of
            the five are `manual`. A rails table that omits this shows five rows that look identical while four of them
            create work for a person.
        eta_note (str | Unset): What the seller is told about timing before they choose the rail.
        requires_verification (bool | Unset): Whether money on this rail may only leave once identity is approved. False
            for account credit only — it never leaves the platform, so there is no transfer for AML to be about.
        fee_bps (int | Unset): The provider fee passed on at cost, in basis points (PayPal 200).
        fee_cap_domestic_minor (int | Unset): Fee cap when the destination is in GB. 0 = uncapped.
        fee_cap_international_minor (int | Unset): Fee cap for every other (or unknown) country. 0 = uncapped.
    """

    id: UUID
    code: str
    name: str
    minimum_minor: int
    active: bool
    fee_note: str | Unset = UNSET
    payout_mode: MarketplacePayoutRailPayoutMode | Unset = UNSET
    eta_note: str | Unset = UNSET
    requires_verification: bool | Unset = UNSET
    fee_bps: int | Unset = UNSET
    fee_cap_domestic_minor: int | Unset = UNSET
    fee_cap_international_minor: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        code = self.code

        name = self.name

        minimum_minor = self.minimum_minor

        active = self.active

        fee_note = self.fee_note

        payout_mode: str | Unset = UNSET
        if not isinstance(self.payout_mode, Unset):
            payout_mode = self.payout_mode.value

        eta_note = self.eta_note

        requires_verification = self.requires_verification

        fee_bps = self.fee_bps

        fee_cap_domestic_minor = self.fee_cap_domestic_minor

        fee_cap_international_minor = self.fee_cap_international_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "code": code,
                "name": name,
                "minimum_minor": minimum_minor,
                "active": active,
            }
        )
        if fee_note is not UNSET:
            field_dict["fee_note"] = fee_note
        if payout_mode is not UNSET:
            field_dict["payout_mode"] = payout_mode
        if eta_note is not UNSET:
            field_dict["eta_note"] = eta_note
        if requires_verification is not UNSET:
            field_dict["requires_verification"] = requires_verification
        if fee_bps is not UNSET:
            field_dict["fee_bps"] = fee_bps
        if fee_cap_domestic_minor is not UNSET:
            field_dict["fee_cap_domestic_minor"] = fee_cap_domestic_minor
        if fee_cap_international_minor is not UNSET:
            field_dict["fee_cap_international_minor"] = fee_cap_international_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        code = d.pop("code")

        name = d.pop("name")

        minimum_minor = d.pop("minimum_minor")

        active = d.pop("active")

        fee_note = d.pop("fee_note", UNSET)

        _payout_mode = d.pop("payout_mode", UNSET)
        payout_mode: MarketplacePayoutRailPayoutMode | Unset
        if isinstance(_payout_mode, Unset):
            payout_mode = UNSET
        else:
            payout_mode = MarketplacePayoutRailPayoutMode(_payout_mode)

        eta_note = d.pop("eta_note", UNSET)

        requires_verification = d.pop("requires_verification", UNSET)

        fee_bps = d.pop("fee_bps", UNSET)

        fee_cap_domestic_minor = d.pop("fee_cap_domestic_minor", UNSET)

        fee_cap_international_minor = d.pop("fee_cap_international_minor", UNSET)

        marketplace_payout_rail = cls(
            id=id,
            code=code,
            name=name,
            minimum_minor=minimum_minor,
            active=active,
            fee_note=fee_note,
            payout_mode=payout_mode,
            eta_note=eta_note,
            requires_verification=requires_verification,
            fee_bps=fee_bps,
            fee_cap_domestic_minor=fee_cap_domestic_minor,
            fee_cap_international_minor=fee_cap_international_minor,
        )

        marketplace_payout_rail.additional_properties = d
        return marketplace_payout_rail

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
