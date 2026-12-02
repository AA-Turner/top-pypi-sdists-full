from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerServicePackage")


@_attrs_define
class ResellerServicePackage:
    """What the move actually did, read back from the rows rather than echoed.

    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plan_code (str):
        plan_version_id (str):
        subscription_id (str): The client's new subscription. This is the row your next wholesale statement is built
            from, which is how the change reaches your bill.
        plan_name (str | Unset):
        package_type (str | Unset): The vendor package template the service now sits on. Empty on our own fleet, where a
            plan names no template because there is no vendor — the plan *is* its entitlement set, applied as a real quota
            on a box we own.
        wholesale_amount_minor (int | None | Unset): What Zinn® will now charge you per period. `null`, never `0`, if
            unpriced.
        wholesale_currency (None | str | Unset):
    """

    site_id: UUID
    plan_code: str
    plan_version_id: str
    subscription_id: str
    plan_name: str | Unset = UNSET
    package_type: str | Unset = UNSET
    wholesale_amount_minor: int | None | Unset = UNSET
    wholesale_currency: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        plan_code = self.plan_code

        plan_version_id = self.plan_version_id

        subscription_id = self.subscription_id

        plan_name = self.plan_name

        package_type = self.package_type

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
                "site_id": site_id,
                "plan_code": plan_code,
                "plan_version_id": plan_version_id,
                "subscription_id": subscription_id,
            }
        )
        if plan_name is not UNSET:
            field_dict["plan_name"] = plan_name
        if package_type is not UNSET:
            field_dict["package_type"] = package_type
        if wholesale_amount_minor is not UNSET:
            field_dict["wholesale_amount_minor"] = wholesale_amount_minor
        if wholesale_currency is not UNSET:
            field_dict["wholesale_currency"] = wholesale_currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        plan_code = d.pop("plan_code")

        plan_version_id = d.pop("plan_version_id")

        subscription_id = d.pop("subscription_id")

        plan_name = d.pop("plan_name", UNSET)

        package_type = d.pop("package_type", UNSET)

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

        reseller_service_package = cls(
            site_id=site_id,
            plan_code=plan_code,
            plan_version_id=plan_version_id,
            subscription_id=subscription_id,
            plan_name=plan_name,
            package_type=package_type,
            wholesale_amount_minor=wholesale_amount_minor,
            wholesale_currency=wholesale_currency,
        )

        reseller_service_package.additional_properties = d
        return reseller_service_package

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
