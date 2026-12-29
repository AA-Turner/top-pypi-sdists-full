from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_sold_box_state import EmailMarketingColdSoldBoxState
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdSoldBox")


@_attrs_define
class EmailMarketingColdSoldBox:
    """
    Attributes:
        id (UUID):
        domain_id (UUID):
        email (str):
        state (EmailMarketingColdSoldBoxState): `paid` is ordered and being created. An order we cannot create yet stays
            `paid` and is retried; it is never given back by itself. `refunded` means our team gave the payment back as
            credit. `ending` = its mailbox was removed by the customer: no further charge, `deleted` within half an hour.
        price_micros (int): Monthly price in USD micros (integer minor units).
        currency (str):  Example: USD.
        paid_through (datetime.datetime):
        first_name (str | Unset):
        last_name (str | Unset):
        late (bool | Unset): The paid mailbox is taking longer than usual to create. Our team is alerted and there is
            nothing to do; the first month starts when the mailbox is ready.
        unpaid_since (datetime.datetime | None | Unset):
        created_at (datetime.datetime | None | Unset):
    """

    id: UUID
    domain_id: UUID
    email: str
    state: EmailMarketingColdSoldBoxState
    price_micros: int
    currency: str
    paid_through: datetime.datetime
    first_name: str | Unset = UNSET
    last_name: str | Unset = UNSET
    late: bool | Unset = UNSET
    unpaid_since: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        domain_id = str(self.domain_id)

        email = self.email

        state = self.state.value

        price_micros = self.price_micros

        currency = self.currency

        paid_through = self.paid_through.isoformat()

        first_name = self.first_name

        last_name = self.last_name

        late = self.late

        unpaid_since: None | str | Unset
        if isinstance(self.unpaid_since, Unset):
            unpaid_since = UNSET
        elif isinstance(self.unpaid_since, datetime.datetime):
            unpaid_since = self.unpaid_since.isoformat()
        else:
            unpaid_since = self.unpaid_since

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "domain_id": domain_id,
                "email": email,
                "state": state,
                "price_micros": price_micros,
                "currency": currency,
                "paid_through": paid_through,
            }
        )
        if first_name is not UNSET:
            field_dict["first_name"] = first_name
        if last_name is not UNSET:
            field_dict["last_name"] = last_name
        if late is not UNSET:
            field_dict["late"] = late
        if unpaid_since is not UNSET:
            field_dict["unpaid_since"] = unpaid_since
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        domain_id = UUID(d.pop("domain_id"))

        email = d.pop("email")

        state = EmailMarketingColdSoldBoxState(d.pop("state"))

        price_micros = d.pop("price_micros")

        currency = d.pop("currency")

        paid_through = datetime.datetime.fromisoformat(d.pop("paid_through"))

        first_name = d.pop("first_name", UNSET)

        last_name = d.pop("last_name", UNSET)

        late = d.pop("late", UNSET)

        def _parse_unpaid_since(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                unpaid_since_type_0 = datetime.datetime.fromisoformat(data)

                return unpaid_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        unpaid_since = _parse_unpaid_since(d.pop("unpaid_since", UNSET))

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        email_marketing_cold_sold_box = cls(
            id=id,
            domain_id=domain_id,
            email=email,
            state=state,
            price_micros=price_micros,
            currency=currency,
            paid_through=paid_through,
            first_name=first_name,
            last_name=last_name,
            late=late,
            unpaid_since=unpaid_since,
            created_at=created_at,
        )

        email_marketing_cold_sold_box.additional_properties = d
        return email_marketing_cold_sold_box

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
