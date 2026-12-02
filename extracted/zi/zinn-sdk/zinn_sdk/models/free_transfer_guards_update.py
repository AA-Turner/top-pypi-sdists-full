from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.free_transfer_ceiling import FreeTransferCeiling


T = TypeVar("T", bound="FreeTransferGuardsUpdate")


@_attrs_define
class FreeTransferGuardsUpdate:
    """
    Attributes:
        transfer_ceiling_minor (FreeTransferCeiling | Unset): Registrar cost up to which the transfer is free, per ISO
            currency in integer minor units (`{"USD": 5000}`). Above it the customer pays `cost - ceiling`. Empty = no
            ceiling.
        unpaid_allowance (int | None | Unset): Free transfers an account that has never paid may take. `null` = no
            limit.
        stay_term_months (int | None | Unset): Months a free-transferred name must stay before it may leave without
            repaying the covered fee. `null` = no stay term.
        require_verified_email (bool | Unset):
        max_free_cost_per_order_minor (int | None | Unset): USD minor units of registrar cost we carry per order. `null`
            = no bound.
        max_free_cost_per_org_day_minor (int | None | Unset): USD minor units we carry per account per 24 hours. `null`
            = no bound.
        max_free_cost_per_partner_day_minor (int | None | Unset): USD minor units we carry per partner per 24 hours.
            `null` = no bound.
        partner_standing_refusal (bool | Unset):
        partner_ceiling_applies (bool | Unset):
    """

    transfer_ceiling_minor: FreeTransferCeiling | Unset = UNSET
    unpaid_allowance: int | None | Unset = UNSET
    stay_term_months: int | None | Unset = UNSET
    require_verified_email: bool | Unset = UNSET
    max_free_cost_per_order_minor: int | None | Unset = UNSET
    max_free_cost_per_org_day_minor: int | None | Unset = UNSET
    max_free_cost_per_partner_day_minor: int | None | Unset = UNSET
    partner_standing_refusal: bool | Unset = UNSET
    partner_ceiling_applies: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        transfer_ceiling_minor: dict[str, Any] | Unset = UNSET
        if not isinstance(self.transfer_ceiling_minor, Unset):
            transfer_ceiling_minor = self.transfer_ceiling_minor.to_dict()

        unpaid_allowance: int | None | Unset
        if isinstance(self.unpaid_allowance, Unset):
            unpaid_allowance = UNSET
        else:
            unpaid_allowance = self.unpaid_allowance

        stay_term_months: int | None | Unset
        if isinstance(self.stay_term_months, Unset):
            stay_term_months = UNSET
        else:
            stay_term_months = self.stay_term_months

        require_verified_email = self.require_verified_email

        max_free_cost_per_order_minor: int | None | Unset
        if isinstance(self.max_free_cost_per_order_minor, Unset):
            max_free_cost_per_order_minor = UNSET
        else:
            max_free_cost_per_order_minor = self.max_free_cost_per_order_minor

        max_free_cost_per_org_day_minor: int | None | Unset
        if isinstance(self.max_free_cost_per_org_day_minor, Unset):
            max_free_cost_per_org_day_minor = UNSET
        else:
            max_free_cost_per_org_day_minor = self.max_free_cost_per_org_day_minor

        max_free_cost_per_partner_day_minor: int | None | Unset
        if isinstance(self.max_free_cost_per_partner_day_minor, Unset):
            max_free_cost_per_partner_day_minor = UNSET
        else:
            max_free_cost_per_partner_day_minor = self.max_free_cost_per_partner_day_minor

        partner_standing_refusal = self.partner_standing_refusal

        partner_ceiling_applies = self.partner_ceiling_applies

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if transfer_ceiling_minor is not UNSET:
            field_dict["transfer_ceiling_minor"] = transfer_ceiling_minor
        if unpaid_allowance is not UNSET:
            field_dict["unpaid_allowance"] = unpaid_allowance
        if stay_term_months is not UNSET:
            field_dict["stay_term_months"] = stay_term_months
        if require_verified_email is not UNSET:
            field_dict["require_verified_email"] = require_verified_email
        if max_free_cost_per_order_minor is not UNSET:
            field_dict["max_free_cost_per_order_minor"] = max_free_cost_per_order_minor
        if max_free_cost_per_org_day_minor is not UNSET:
            field_dict["max_free_cost_per_org_day_minor"] = max_free_cost_per_org_day_minor
        if max_free_cost_per_partner_day_minor is not UNSET:
            field_dict["max_free_cost_per_partner_day_minor"] = max_free_cost_per_partner_day_minor
        if partner_standing_refusal is not UNSET:
            field_dict["partner_standing_refusal"] = partner_standing_refusal
        if partner_ceiling_applies is not UNSET:
            field_dict["partner_ceiling_applies"] = partner_ceiling_applies

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.free_transfer_ceiling import FreeTransferCeiling  # noqa: PLC0415

        d = dict(src_dict)
        _transfer_ceiling_minor = d.pop("transfer_ceiling_minor", UNSET)
        transfer_ceiling_minor: FreeTransferCeiling | Unset
        if isinstance(_transfer_ceiling_minor, Unset):
            transfer_ceiling_minor = UNSET
        else:
            transfer_ceiling_minor = FreeTransferCeiling.from_dict(_transfer_ceiling_minor)

        def _parse_unpaid_allowance(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        unpaid_allowance = _parse_unpaid_allowance(d.pop("unpaid_allowance", UNSET))

        def _parse_stay_term_months(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        stay_term_months = _parse_stay_term_months(d.pop("stay_term_months", UNSET))

        require_verified_email = d.pop("require_verified_email", UNSET)

        def _parse_max_free_cost_per_order_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        max_free_cost_per_order_minor = _parse_max_free_cost_per_order_minor(
            d.pop("max_free_cost_per_order_minor", UNSET)
        )

        def _parse_max_free_cost_per_org_day_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        max_free_cost_per_org_day_minor = _parse_max_free_cost_per_org_day_minor(
            d.pop("max_free_cost_per_org_day_minor", UNSET)
        )

        def _parse_max_free_cost_per_partner_day_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        max_free_cost_per_partner_day_minor = _parse_max_free_cost_per_partner_day_minor(
            d.pop("max_free_cost_per_partner_day_minor", UNSET)
        )

        partner_standing_refusal = d.pop("partner_standing_refusal", UNSET)

        partner_ceiling_applies = d.pop("partner_ceiling_applies", UNSET)

        free_transfer_guards_update = cls(
            transfer_ceiling_minor=transfer_ceiling_minor,
            unpaid_allowance=unpaid_allowance,
            stay_term_months=stay_term_months,
            require_verified_email=require_verified_email,
            max_free_cost_per_order_minor=max_free_cost_per_order_minor,
            max_free_cost_per_org_day_minor=max_free_cost_per_org_day_minor,
            max_free_cost_per_partner_day_minor=max_free_cost_per_partner_day_minor,
            partner_standing_refusal=partner_standing_refusal,
            partner_ceiling_applies=partner_ceiling_applies,
        )

        return free_transfer_guards_update
