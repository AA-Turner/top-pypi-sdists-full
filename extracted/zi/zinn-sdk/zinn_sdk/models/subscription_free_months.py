from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.subscription_free_months_renewal_charge_type_0 import SubscriptionFreeMonthsRenewalChargeType0


T = TypeVar("T", bound="SubscriptionFreeMonths")


@_attrs_define
class SubscriptionFreeMonths:
    """One offer's free months on a package. Renewals inside the window bill nothing, except an upgrade made during or just
    before the window, which pays only the price difference.

        Attributes:
            promotion (str): The offer key, e.g. `store_3_free`.
            headline (str):
            months (int):
            free_from (datetime.datetime):
            free_until (datetime.datetime): The package is paid up until this moment.
            in_free_period (bool): `true` once the free months have started.
            renewal_charge (None | SubscriptionFreeMonthsRenewalChargeType0): What each renewal inside the window charges
                after an upgrade (the price difference), or `null` when the renewals are free.
            code (None | str | Unset): The offer's checkout code, if it has one.
            subscription_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    promotion: str
    headline: str
    months: int
    free_from: datetime.datetime
    free_until: datetime.datetime
    in_free_period: bool
    renewal_charge: None | SubscriptionFreeMonthsRenewalChargeType0
    code: None | str | Unset = UNSET
    subscription_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.subscription_free_months_renewal_charge_type_0 import SubscriptionFreeMonthsRenewalChargeType0  # noqa: PLC0415

        promotion = self.promotion

        headline = self.headline

        months = self.months

        free_from = self.free_from.isoformat()

        free_until = self.free_until.isoformat()

        in_free_period = self.in_free_period

        renewal_charge: dict[str, Any] | None
        if isinstance(self.renewal_charge, SubscriptionFreeMonthsRenewalChargeType0):
            renewal_charge = self.renewal_charge.to_dict()
        else:
            renewal_charge = self.renewal_charge

        code: None | str | Unset
        if isinstance(self.code, Unset):
            code = UNSET
        else:
            code = self.code

        subscription_id: str | Unset = UNSET
        if not isinstance(self.subscription_id, Unset):
            subscription_id = str(self.subscription_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "promotion": promotion,
                "headline": headline,
                "months": months,
                "free_from": free_from,
                "free_until": free_until,
                "in_free_period": in_free_period,
                "renewal_charge": renewal_charge,
            }
        )
        if code is not UNSET:
            field_dict["code"] = code
        if subscription_id is not UNSET:
            field_dict["subscription_id"] = subscription_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.subscription_free_months_renewal_charge_type_0 import SubscriptionFreeMonthsRenewalChargeType0  # noqa: PLC0415

        d = dict(src_dict)
        promotion = d.pop("promotion")

        headline = d.pop("headline")

        months = d.pop("months")

        free_from = datetime.datetime.fromisoformat(d.pop("free_from"))

        free_until = datetime.datetime.fromisoformat(d.pop("free_until"))

        in_free_period = d.pop("in_free_period")

        def _parse_renewal_charge(data: object) -> None | SubscriptionFreeMonthsRenewalChargeType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                renewal_charge_type_0 = SubscriptionFreeMonthsRenewalChargeType0.from_dict(data)

                return renewal_charge_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SubscriptionFreeMonthsRenewalChargeType0, data)

        renewal_charge = _parse_renewal_charge(d.pop("renewal_charge"))

        def _parse_code(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        code = _parse_code(d.pop("code", UNSET))

        _subscription_id = d.pop("subscription_id", UNSET)
        subscription_id: UUID | Unset
        if isinstance(_subscription_id, Unset):
            subscription_id = UNSET
        else:
            subscription_id = UUID(_subscription_id)

        subscription_free_months = cls(
            promotion=promotion,
            headline=headline,
            months=months,
            free_from=free_from,
            free_until=free_until,
            in_free_period=in_free_period,
            renewal_charge=renewal_charge,
            code=code,
            subscription_id=subscription_id,
        )

        subscription_free_months.additional_properties = d
        return subscription_free_months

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
