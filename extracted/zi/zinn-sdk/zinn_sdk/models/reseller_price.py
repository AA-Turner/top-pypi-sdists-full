from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_price_price_source import ResellerPricePriceSource
from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerPrice")


@_attrs_define
class ResellerPrice:
    """
    Attributes:
        plan_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plan_code (str):
        plan_name (str):
        interval (str):
        currency (str):
        amount_minor (int): What YOUR client pays, in minor units.
        is_active (bool):
        price_source (ResellerPricePriceSource): Whether the price is one you set, one derived from list by your default
            markup, or absent because the catalogue holds no price in this currency.
        id (None | Unset | UUID): Null when you have not authored this row yet.
        list_amount_minor (int | None | Unset): Zinn®'s list price for the same plan.
        wholesale_amount_minor (int | None | Unset): What the plan costs YOU after your wholesale discount.
        wholesale_discount_bps (int | Unset):
        wholesale_scope (str | Unset): Which wholesale rate priced the plan for you: `fair_use_included` when the plan
            is site hosting inside your flat tier's fair use, so it costs you nothing per client (owner answer A280, P5-164;
            the screen says "Included", never a 0.00 price), otherwise the rate's scope (`program_product_line`, `program`,
            `platform_product_line`, `platform`) or an empty string when no rate is in force.
    """

    plan_id: UUID
    plan_code: str
    plan_name: str
    interval: str
    currency: str
    amount_minor: int
    is_active: bool
    price_source: ResellerPricePriceSource
    id: None | Unset | UUID = UNSET
    list_amount_minor: int | None | Unset = UNSET
    wholesale_amount_minor: int | None | Unset = UNSET
    wholesale_discount_bps: int | Unset = UNSET
    wholesale_scope: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_id = str(self.plan_id)

        plan_code = self.plan_code

        plan_name = self.plan_name

        interval = self.interval

        currency = self.currency

        amount_minor = self.amount_minor

        is_active = self.is_active

        price_source = self.price_source.value

        id: None | str | Unset
        if isinstance(self.id, Unset):
            id = UNSET
        elif isinstance(self.id, UUID):
            id = str(self.id)
        else:
            id = self.id

        list_amount_minor: int | None | Unset
        if isinstance(self.list_amount_minor, Unset):
            list_amount_minor = UNSET
        else:
            list_amount_minor = self.list_amount_minor

        wholesale_amount_minor: int | None | Unset
        if isinstance(self.wholesale_amount_minor, Unset):
            wholesale_amount_minor = UNSET
        else:
            wholesale_amount_minor = self.wholesale_amount_minor

        wholesale_discount_bps = self.wholesale_discount_bps

        wholesale_scope = self.wholesale_scope

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_id": plan_id,
                "plan_code": plan_code,
                "plan_name": plan_name,
                "interval": interval,
                "currency": currency,
                "amount_minor": amount_minor,
                "is_active": is_active,
                "price_source": price_source,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if list_amount_minor is not UNSET:
            field_dict["list_amount_minor"] = list_amount_minor
        if wholesale_amount_minor is not UNSET:
            field_dict["wholesale_amount_minor"] = wholesale_amount_minor
        if wholesale_discount_bps is not UNSET:
            field_dict["wholesale_discount_bps"] = wholesale_discount_bps
        if wholesale_scope is not UNSET:
            field_dict["wholesale_scope"] = wholesale_scope

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_id = UUID(d.pop("plan_id"))

        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        interval = d.pop("interval")

        currency = d.pop("currency")

        amount_minor = d.pop("amount_minor")

        is_active = d.pop("is_active")

        price_source = ResellerPricePriceSource(d.pop("price_source"))

        def _parse_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                id_type_0 = UUID(data)

                return id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        id = _parse_id(d.pop("id", UNSET))

        def _parse_list_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        list_amount_minor = _parse_list_amount_minor(d.pop("list_amount_minor", UNSET))

        def _parse_wholesale_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        wholesale_amount_minor = _parse_wholesale_amount_minor(d.pop("wholesale_amount_minor", UNSET))

        wholesale_discount_bps = d.pop("wholesale_discount_bps", UNSET)

        wholesale_scope = d.pop("wholesale_scope", UNSET)

        reseller_price = cls(
            plan_id=plan_id,
            plan_code=plan_code,
            plan_name=plan_name,
            interval=interval,
            currency=currency,
            amount_minor=amount_minor,
            is_active=is_active,
            price_source=price_source,
            id=id,
            list_amount_minor=list_amount_minor,
            wholesale_amount_minor=wholesale_amount_minor,
            wholesale_discount_bps=wholesale_discount_bps,
            wholesale_scope=wholesale_scope,
        )

        reseller_price.additional_properties = d
        return reseller_price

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
