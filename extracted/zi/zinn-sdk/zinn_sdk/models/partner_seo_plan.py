from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_seo_plan_status import PartnerSeoPlanStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_seo_plan_period import PartnerSeoPlanPeriod
    from ..models.partner_seo_plan_price import PartnerSeoPlanPrice


T = TypeVar("T", bound="PartnerSeoPlan")


@_attrs_define
class PartnerSeoPlan:
    """
    Attributes:
        plan_id (UUID):
        plan_code (str):
        status (PartnerSeoPlanStatus):
        test (bool):
        price (PartnerSeoPlanPrice):
        paid_through (datetime.date):
        periods (list[PartnerSeoPlanPeriod]):
        period (PartnerSeoPlanPeriod | Unset):
        buyer_ref (str | Unset):
        external_id (str | Unset):
        renews_as (None | str | Unset):
        end_reason (None | str | Unset):
        brand_id (UUID | Unset):
        brand_website (str | Unset):
        created_at (datetime.datetime | Unset):
        updated_at (datetime.datetime | Unset):
    """

    plan_id: UUID
    plan_code: str
    status: PartnerSeoPlanStatus
    test: bool
    price: PartnerSeoPlanPrice
    paid_through: datetime.date
    periods: list[PartnerSeoPlanPeriod]
    period: PartnerSeoPlanPeriod | Unset = UNSET
    buyer_ref: str | Unset = UNSET
    external_id: str | Unset = UNSET
    renews_as: None | str | Unset = UNSET
    end_reason: None | str | Unset = UNSET
    brand_id: UUID | Unset = UNSET
    brand_website: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_id = str(self.plan_id)

        plan_code = self.plan_code

        status = self.status.value

        test = self.test

        price = self.price.to_dict()

        paid_through = self.paid_through.isoformat()

        periods = []
        for periods_item_data in self.periods:
            periods_item = periods_item_data.to_dict()
            periods.append(periods_item)

        period: dict[str, Any] | Unset = UNSET
        if not isinstance(self.period, Unset):
            period = self.period.to_dict()

        buyer_ref = self.buyer_ref

        external_id = self.external_id

        renews_as: None | str | Unset
        if isinstance(self.renews_as, Unset):
            renews_as = UNSET
        else:
            renews_as = self.renews_as

        end_reason: None | str | Unset
        if isinstance(self.end_reason, Unset):
            end_reason = UNSET
        else:
            end_reason = self.end_reason

        brand_id: str | Unset = UNSET
        if not isinstance(self.brand_id, Unset):
            brand_id = str(self.brand_id)

        brand_website = self.brand_website

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_id": plan_id,
                "plan_code": plan_code,
                "status": status,
                "test": test,
                "price": price,
                "paid_through": paid_through,
                "periods": periods,
            }
        )
        if period is not UNSET:
            field_dict["period"] = period
        if buyer_ref is not UNSET:
            field_dict["buyer_ref"] = buyer_ref
        if external_id is not UNSET:
            field_dict["external_id"] = external_id
        if renews_as is not UNSET:
            field_dict["renews_as"] = renews_as
        if end_reason is not UNSET:
            field_dict["end_reason"] = end_reason
        if brand_id is not UNSET:
            field_dict["brand_id"] = brand_id
        if brand_website is not UNSET:
            field_dict["brand_website"] = brand_website
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_seo_plan_period import PartnerSeoPlanPeriod  # noqa: PLC0415
        from ..models.partner_seo_plan_price import PartnerSeoPlanPrice  # noqa: PLC0415

        d = dict(src_dict)
        plan_id = UUID(d.pop("plan_id"))

        plan_code = d.pop("plan_code")

        status = PartnerSeoPlanStatus(d.pop("status"))

        test = d.pop("test")

        price = PartnerSeoPlanPrice.from_dict(d.pop("price"))

        paid_through = datetime.date.fromisoformat(d.pop("paid_through"))

        periods = []
        _periods = d.pop("periods")
        for periods_item_data in _periods:
            periods_item = PartnerSeoPlanPeriod.from_dict(periods_item_data)

            periods.append(periods_item)

        _period = d.pop("period", UNSET)
        period: PartnerSeoPlanPeriod | Unset
        if isinstance(_period, Unset):
            period = UNSET
        else:
            period = PartnerSeoPlanPeriod.from_dict(_period)

        buyer_ref = d.pop("buyer_ref", UNSET)

        external_id = d.pop("external_id", UNSET)

        def _parse_renews_as(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        renews_as = _parse_renews_as(d.pop("renews_as", UNSET))

        def _parse_end_reason(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        end_reason = _parse_end_reason(d.pop("end_reason", UNSET))

        _brand_id = d.pop("brand_id", UNSET)
        brand_id: UUID | Unset
        if isinstance(_brand_id, Unset):
            brand_id = UNSET
        else:
            brand_id = UUID(_brand_id)

        brand_website = d.pop("brand_website", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        partner_seo_plan = cls(
            plan_id=plan_id,
            plan_code=plan_code,
            status=status,
            test=test,
            price=price,
            paid_through=paid_through,
            periods=periods,
            period=period,
            buyer_ref=buyer_ref,
            external_id=external_id,
            renews_as=renews_as,
            end_reason=end_reason,
            brand_id=brand_id,
            brand_website=brand_website,
            created_at=created_at,
            updated_at=updated_at,
        )

        partner_seo_plan.additional_properties = d
        return partner_seo_plan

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
