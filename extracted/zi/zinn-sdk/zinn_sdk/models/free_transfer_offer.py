from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.free_transfer_ceiling import FreeTransferCeiling


T = TypeVar("T", bound="FreeTransferOffer")


@_attrs_define
class FreeTransferOffer:
    """
    Attributes:
        id (UUID):
        code (str):
        automatic (bool):
        active (bool):
        live (bool): Active and inside its date window now.
        reseller_org_id (None | UUID):
        starts_at (datetime.datetime | None):
        ends_at (datetime.datetime | None):
        transfer_ceiling_minor (FreeTransferCeiling): Registrar cost up to which the transfer is free, per ISO currency
            in integer minor units (`{"USD": 5000}`). Above it the customer pays `cost - ceiling`. Empty = no ceiling.
        unpaid_allowance (int | None):
        stay_term_months (int | None):
        require_verified_email (bool):
        max_free_cost_per_order_minor (int | None):
        max_free_cost_per_org_day_minor (int | None):
        max_free_cost_per_partner_day_minor (int | None):
        partner_standing_refusal (bool):
        partner_ceiling_applies (bool):
        updated_at (datetime.datetime):
    """

    id: UUID
    code: str
    automatic: bool
    active: bool
    live: bool
    reseller_org_id: None | UUID
    starts_at: datetime.datetime | None
    ends_at: datetime.datetime | None
    transfer_ceiling_minor: FreeTransferCeiling
    unpaid_allowance: int | None
    stay_term_months: int | None
    require_verified_email: bool
    max_free_cost_per_order_minor: int | None
    max_free_cost_per_org_day_minor: int | None
    max_free_cost_per_partner_day_minor: int | None
    partner_standing_refusal: bool
    partner_ceiling_applies: bool
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        code = self.code

        automatic = self.automatic

        active = self.active

        live = self.live

        reseller_org_id: None | str
        if isinstance(self.reseller_org_id, UUID):
            reseller_org_id = str(self.reseller_org_id)
        else:
            reseller_org_id = self.reseller_org_id

        starts_at: None | str
        if isinstance(self.starts_at, datetime.datetime):
            starts_at = self.starts_at.isoformat()
        else:
            starts_at = self.starts_at

        ends_at: None | str
        if isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        transfer_ceiling_minor = self.transfer_ceiling_minor.to_dict()

        unpaid_allowance: int | None
        unpaid_allowance = self.unpaid_allowance

        stay_term_months: int | None
        stay_term_months = self.stay_term_months

        require_verified_email = self.require_verified_email

        max_free_cost_per_order_minor: int | None
        max_free_cost_per_order_minor = self.max_free_cost_per_order_minor

        max_free_cost_per_org_day_minor: int | None
        max_free_cost_per_org_day_minor = self.max_free_cost_per_org_day_minor

        max_free_cost_per_partner_day_minor: int | None
        max_free_cost_per_partner_day_minor = self.max_free_cost_per_partner_day_minor

        partner_standing_refusal = self.partner_standing_refusal

        partner_ceiling_applies = self.partner_ceiling_applies

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "code": code,
                "automatic": automatic,
                "active": active,
                "live": live,
                "reseller_org_id": reseller_org_id,
                "starts_at": starts_at,
                "ends_at": ends_at,
                "transfer_ceiling_minor": transfer_ceiling_minor,
                "unpaid_allowance": unpaid_allowance,
                "stay_term_months": stay_term_months,
                "require_verified_email": require_verified_email,
                "max_free_cost_per_order_minor": max_free_cost_per_order_minor,
                "max_free_cost_per_org_day_minor": max_free_cost_per_org_day_minor,
                "max_free_cost_per_partner_day_minor": max_free_cost_per_partner_day_minor,
                "partner_standing_refusal": partner_standing_refusal,
                "partner_ceiling_applies": partner_ceiling_applies,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.free_transfer_ceiling import FreeTransferCeiling  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        code = d.pop("code")

        automatic = d.pop("automatic")

        active = d.pop("active")

        live = d.pop("live")

        def _parse_reseller_org_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reseller_org_id_type_0 = UUID(data)

                return reseller_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        reseller_org_id = _parse_reseller_org_id(d.pop("reseller_org_id"))

        def _parse_starts_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                starts_at_type_0 = datetime.datetime.fromisoformat(data)

                return starts_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        starts_at = _parse_starts_at(d.pop("starts_at"))

        def _parse_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ends_at = _parse_ends_at(d.pop("ends_at"))

        transfer_ceiling_minor = FreeTransferCeiling.from_dict(d.pop("transfer_ceiling_minor"))

        def _parse_unpaid_allowance(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        unpaid_allowance = _parse_unpaid_allowance(d.pop("unpaid_allowance"))

        def _parse_stay_term_months(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        stay_term_months = _parse_stay_term_months(d.pop("stay_term_months"))

        require_verified_email = d.pop("require_verified_email")

        def _parse_max_free_cost_per_order_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_free_cost_per_order_minor = _parse_max_free_cost_per_order_minor(d.pop("max_free_cost_per_order_minor"))

        def _parse_max_free_cost_per_org_day_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_free_cost_per_org_day_minor = _parse_max_free_cost_per_org_day_minor(
            d.pop("max_free_cost_per_org_day_minor")
        )

        def _parse_max_free_cost_per_partner_day_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_free_cost_per_partner_day_minor = _parse_max_free_cost_per_partner_day_minor(
            d.pop("max_free_cost_per_partner_day_minor")
        )

        partner_standing_refusal = d.pop("partner_standing_refusal")

        partner_ceiling_applies = d.pop("partner_ceiling_applies")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        free_transfer_offer = cls(
            id=id,
            code=code,
            automatic=automatic,
            active=active,
            live=live,
            reseller_org_id=reseller_org_id,
            starts_at=starts_at,
            ends_at=ends_at,
            transfer_ceiling_minor=transfer_ceiling_minor,
            unpaid_allowance=unpaid_allowance,
            stay_term_months=stay_term_months,
            require_verified_email=require_verified_email,
            max_free_cost_per_order_minor=max_free_cost_per_order_minor,
            max_free_cost_per_org_day_minor=max_free_cost_per_org_day_minor,
            max_free_cost_per_partner_day_minor=max_free_cost_per_partner_day_minor,
            partner_standing_refusal=partner_standing_refusal,
            partner_ceiling_applies=partner_ceiling_applies,
            updated_at=updated_at,
        )

        free_transfer_offer.additional_properties = d
        return free_transfer_offer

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
