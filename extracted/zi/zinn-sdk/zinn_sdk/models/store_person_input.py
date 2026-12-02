from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.store_person_input_op import StorePersonInputOp
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.store_person_input_total_spent import StorePersonInputTotalSpent


T = TypeVar("T", bound="StorePersonInput")


@_attrs_define
class StorePersonInput:
    """
    Attributes:
        source (str): wp_user, woo_customer or an integration key.
        external_id (str): The store's own id for the person.
        op (StorePersonInputOp | Unset):  Default: StorePersonInputOp.UPSERT.
        email (str | Unset): Required for upsert.
        phone (str | Unset): E.164; any other value is ignored.
        first_name (str | Unset):
        last_name (str | Unset):
        locale (str | Unset):
        role (str | Unset):
        country (str | Unset):
        registered_at (datetime.datetime | Unset):
        order_count (int | Unset):
        paid_orders (int | Unset): Orders the customer paid for; the soft opt-in needs at least 1.
        total_spent (StorePersonInputTotalSpent | Unset):
        last_order_at (datetime.datetime | Unset):
    """

    source: str
    external_id: str
    op: StorePersonInputOp | Unset = StorePersonInputOp.UPSERT
    email: str | Unset = UNSET
    phone: str | Unset = UNSET
    first_name: str | Unset = UNSET
    last_name: str | Unset = UNSET
    locale: str | Unset = UNSET
    role: str | Unset = UNSET
    country: str | Unset = UNSET
    registered_at: datetime.datetime | Unset = UNSET
    order_count: int | Unset = UNSET
    paid_orders: int | Unset = UNSET
    total_spent: StorePersonInputTotalSpent | Unset = UNSET
    last_order_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source

        external_id = self.external_id

        op: str | Unset = UNSET
        if not isinstance(self.op, Unset):
            op = self.op.value

        email = self.email

        phone = self.phone

        first_name = self.first_name

        last_name = self.last_name

        locale = self.locale

        role = self.role

        country = self.country

        registered_at: str | Unset = UNSET
        if not isinstance(self.registered_at, Unset):
            registered_at = self.registered_at.isoformat()

        order_count = self.order_count

        paid_orders = self.paid_orders

        total_spent: dict[str, Any] | Unset = UNSET
        if not isinstance(self.total_spent, Unset):
            total_spent = self.total_spent.to_dict()

        last_order_at: str | Unset = UNSET
        if not isinstance(self.last_order_at, Unset):
            last_order_at = self.last_order_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "external_id": external_id,
            }
        )
        if op is not UNSET:
            field_dict["op"] = op
        if email is not UNSET:
            field_dict["email"] = email
        if phone is not UNSET:
            field_dict["phone"] = phone
        if first_name is not UNSET:
            field_dict["first_name"] = first_name
        if last_name is not UNSET:
            field_dict["last_name"] = last_name
        if locale is not UNSET:
            field_dict["locale"] = locale
        if role is not UNSET:
            field_dict["role"] = role
        if country is not UNSET:
            field_dict["country"] = country
        if registered_at is not UNSET:
            field_dict["registered_at"] = registered_at
        if order_count is not UNSET:
            field_dict["order_count"] = order_count
        if paid_orders is not UNSET:
            field_dict["paid_orders"] = paid_orders
        if total_spent is not UNSET:
            field_dict["total_spent"] = total_spent
        if last_order_at is not UNSET:
            field_dict["last_order_at"] = last_order_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.store_person_input_total_spent import StorePersonInputTotalSpent  # noqa: PLC0415

        d = dict(src_dict)
        source = d.pop("source")

        external_id = d.pop("external_id")

        _op = d.pop("op", UNSET)
        op: StorePersonInputOp | Unset
        if isinstance(_op, Unset):
            op = UNSET
        else:
            op = StorePersonInputOp(_op)

        email = d.pop("email", UNSET)

        phone = d.pop("phone", UNSET)

        first_name = d.pop("first_name", UNSET)

        last_name = d.pop("last_name", UNSET)

        locale = d.pop("locale", UNSET)

        role = d.pop("role", UNSET)

        country = d.pop("country", UNSET)

        _registered_at = d.pop("registered_at", UNSET)
        registered_at: datetime.datetime | Unset
        if isinstance(_registered_at, Unset):
            registered_at = UNSET
        else:
            registered_at = datetime.datetime.fromisoformat(_registered_at)

        order_count = d.pop("order_count", UNSET)

        paid_orders = d.pop("paid_orders", UNSET)

        _total_spent = d.pop("total_spent", UNSET)
        total_spent: StorePersonInputTotalSpent | Unset
        if isinstance(_total_spent, Unset):
            total_spent = UNSET
        else:
            total_spent = StorePersonInputTotalSpent.from_dict(_total_spent)

        _last_order_at = d.pop("last_order_at", UNSET)
        last_order_at: datetime.datetime | Unset
        if isinstance(_last_order_at, Unset):
            last_order_at = UNSET
        else:
            last_order_at = datetime.datetime.fromisoformat(_last_order_at)

        store_person_input = cls(
            source=source,
            external_id=external_id,
            op=op,
            email=email,
            phone=phone,
            first_name=first_name,
            last_name=last_name,
            locale=locale,
            role=role,
            country=country,
            registered_at=registered_at,
            order_count=order_count,
            paid_orders=paid_orders,
            total_spent=total_spent,
            last_order_at=last_order_at,
        )

        store_person_input.additional_properties = d
        return store_person_input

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
