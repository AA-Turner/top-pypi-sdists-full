from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_came_from_detail import AdminCameFromDetail


T = TypeVar("T", bound="AdminFreePlanCustomer")


@_attrs_define
class AdminFreePlanCustomer:
    """
    Attributes:
        subscription_id (UUID):
        org_id (UUID):
        customer (str):
        product_line (str):
        plan (str):
        status (str):
        started_at (datetime.datetime):
        came_from (str): Where the account came from, as the English sentence the staff e-mails carry.
        upgraded (bool):
        test (bool):
        came_from_detail (AdminCameFromDetail | None | Unset): The same facts as `came_from`, as codes and data, so the
            admin words them in the reader's language (ADMINWALK CAMEFROM). `null` when the account could not be read.
        last_seen_at (datetime.datetime | None | Unset):
    """

    subscription_id: UUID
    org_id: UUID
    customer: str
    product_line: str
    plan: str
    status: str
    started_at: datetime.datetime
    came_from: str
    upgraded: bool
    test: bool
    came_from_detail: AdminCameFromDetail | None | Unset = UNSET
    last_seen_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_came_from_detail import AdminCameFromDetail  # noqa: PLC0415

        subscription_id = str(self.subscription_id)

        org_id = str(self.org_id)

        customer = self.customer

        product_line = self.product_line

        plan = self.plan

        status = self.status

        started_at = self.started_at.isoformat()

        came_from = self.came_from

        upgraded = self.upgraded

        test = self.test

        came_from_detail: dict[str, Any] | None | Unset
        if isinstance(self.came_from_detail, Unset):
            came_from_detail = UNSET
        elif isinstance(self.came_from_detail, AdminCameFromDetail):
            came_from_detail = self.came_from_detail.to_dict()
        else:
            came_from_detail = self.came_from_detail

        last_seen_at: None | str | Unset
        if isinstance(self.last_seen_at, Unset):
            last_seen_at = UNSET
        elif isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subscription_id": subscription_id,
                "org_id": org_id,
                "customer": customer,
                "product_line": product_line,
                "plan": plan,
                "status": status,
                "started_at": started_at,
                "came_from": came_from,
                "upgraded": upgraded,
                "test": test,
            }
        )
        if came_from_detail is not UNSET:
            field_dict["came_from_detail"] = came_from_detail
        if last_seen_at is not UNSET:
            field_dict["last_seen_at"] = last_seen_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_came_from_detail import AdminCameFromDetail  # noqa: PLC0415

        d = dict(src_dict)
        subscription_id = UUID(d.pop("subscription_id"))

        org_id = UUID(d.pop("org_id"))

        customer = d.pop("customer")

        product_line = d.pop("product_line")

        plan = d.pop("plan")

        status = d.pop("status")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        came_from = d.pop("came_from")

        upgraded = d.pop("upgraded")

        test = d.pop("test")

        def _parse_came_from_detail(data: object) -> AdminCameFromDetail | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                came_from_detail_type_0 = AdminCameFromDetail.from_dict(data)

                return came_from_detail_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminCameFromDetail | None | Unset, data)

        came_from_detail = _parse_came_from_detail(d.pop("came_from_detail", UNSET))

        def _parse_last_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at", UNSET))

        admin_free_plan_customer = cls(
            subscription_id=subscription_id,
            org_id=org_id,
            customer=customer,
            product_line=product_line,
            plan=plan,
            status=status,
            started_at=started_at,
            came_from=came_from,
            upgraded=upgraded,
            test=test,
            came_from_detail=came_from_detail,
            last_seen_at=last_seen_at,
        )

        admin_free_plan_customer.additional_properties = d
        return admin_free_plan_customer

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
