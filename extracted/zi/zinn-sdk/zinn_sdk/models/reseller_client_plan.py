from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerClientPlan")


@_attrs_define
class ResellerClientPlan:
    """
    Attributes:
        client_org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        created (bool): True when this call granted the plan, false when the client was already on it. A retried
            provision needs the difference without inferring it from a timestamp.
        subscription_id (None | str | Unset): Pass this as `subscription_id` on `createSite`. Null when the client is on
            no plan — provisioning a site in that state is what leaves it unbilled.
        plan_code (None | str | Unset):
        plan_name (None | str | Unset):
        interval (None | str | Unset):
        wholesale_amount_minor (int | None | Unset): What Zinn® charges you per period. `null`, never `0`, when
            unpriced.
        wholesale_currency (None | str | Unset):
    """

    client_org_id: UUID
    created: bool
    subscription_id: None | str | Unset = UNSET
    plan_code: None | str | Unset = UNSET
    plan_name: None | str | Unset = UNSET
    interval: None | str | Unset = UNSET
    wholesale_amount_minor: int | None | Unset = UNSET
    wholesale_currency: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        client_org_id = str(self.client_org_id)

        created = self.created

        subscription_id: None | str | Unset
        if isinstance(self.subscription_id, Unset):
            subscription_id = UNSET
        else:
            subscription_id = self.subscription_id

        plan_code: None | str | Unset
        if isinstance(self.plan_code, Unset):
            plan_code = UNSET
        else:
            plan_code = self.plan_code

        plan_name: None | str | Unset
        if isinstance(self.plan_name, Unset):
            plan_name = UNSET
        else:
            plan_name = self.plan_name

        interval: None | str | Unset
        if isinstance(self.interval, Unset):
            interval = UNSET
        else:
            interval = self.interval

        wholesale_amount_minor: int | None | Unset
        if isinstance(self.wholesale_amount_minor, Unset):
            wholesale_amount_minor = UNSET
        else:
            wholesale_amount_minor = self.wholesale_amount_minor

        wholesale_currency: None | str | Unset
        if isinstance(self.wholesale_currency, Unset):
            wholesale_currency = UNSET
        else:
            wholesale_currency = self.wholesale_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "client_org_id": client_org_id,
                "created": created,
            }
        )
        if subscription_id is not UNSET:
            field_dict["subscription_id"] = subscription_id
        if plan_code is not UNSET:
            field_dict["plan_code"] = plan_code
        if plan_name is not UNSET:
            field_dict["plan_name"] = plan_name
        if interval is not UNSET:
            field_dict["interval"] = interval
        if wholesale_amount_minor is not UNSET:
            field_dict["wholesale_amount_minor"] = wholesale_amount_minor
        if wholesale_currency is not UNSET:
            field_dict["wholesale_currency"] = wholesale_currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        client_org_id = UUID(d.pop("client_org_id"))

        created = d.pop("created")

        def _parse_subscription_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        subscription_id = _parse_subscription_id(d.pop("subscription_id", UNSET))

        def _parse_plan_code(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        plan_code = _parse_plan_code(d.pop("plan_code", UNSET))

        def _parse_plan_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        plan_name = _parse_plan_name(d.pop("plan_name", UNSET))

        def _parse_interval(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        interval = _parse_interval(d.pop("interval", UNSET))

        def _parse_wholesale_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        wholesale_amount_minor = _parse_wholesale_amount_minor(d.pop("wholesale_amount_minor", UNSET))

        def _parse_wholesale_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        wholesale_currency = _parse_wholesale_currency(d.pop("wholesale_currency", UNSET))

        reseller_client_plan = cls(
            client_org_id=client_org_id,
            created=created,
            subscription_id=subscription_id,
            plan_code=plan_code,
            plan_name=plan_name,
            interval=interval,
            wholesale_amount_minor=wholesale_amount_minor,
            wholesale_currency=wholesale_currency,
        )

        reseller_client_plan.additional_properties = d
        return reseller_client_plan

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
