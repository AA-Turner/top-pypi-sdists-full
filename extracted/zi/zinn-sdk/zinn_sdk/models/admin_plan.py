from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_plan_interval import AdminPlanInterval
from ..models.admin_plan_status import AdminPlanStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminPlan")


@_attrs_define
class AdminPlan:
    """A plan for the staff catalog (engine-priced, flat minor units + code).

    Attributes:
        code (str):
        name (str):
        product_line (str):
        interval (AdminPlanInterval):
        price_minor (int):
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        status (AdminPlanStatus):
        sites_included (int | None | Unset): Websites included. -1 = unlimited; null = the plan does not state a limit
            (which is NOT a promise of unlimited).
        disk_gb (int | None | Unset): Disk allowance in GB. -1 = unlimited; null = the plan does not state a limit.
        bandwidth_tb (int | None | Unset): Monthly bandwidth allowance in **TB**. -1 = unlimited; null = the plan does
            not state a limit. Was `bandwidth_gb`, which named an entitlement key that has never existed - the registry
            declares `bandwidth_tb` - so the field could only ever be null; and while null meant "unlimited" that made admin
            report unlimited bandwidth for every plan, including eleven managed cloud/VPS plans really capped at 1-40 TB.
        mailboxes (int | None | Unset): Mailboxes per domain. -1 = unlimited; null = the plan does not state a limit.
        features (list[str] | Unset):
        trial_days (int | None | Unset):
        version (int | Unset): The ordinal of the plan's current active version. Shown so staff can see an edit took
            effect: `revisePlan` mints a new version, it does not rewrite the old one.
    """

    code: str
    name: str
    product_line: str
    interval: AdminPlanInterval
    price_minor: int
    currency: str
    status: AdminPlanStatus
    sites_included: int | None | Unset = UNSET
    disk_gb: int | None | Unset = UNSET
    bandwidth_tb: int | None | Unset = UNSET
    mailboxes: int | None | Unset = UNSET
    features: list[str] | Unset = UNSET
    trial_days: int | None | Unset = UNSET
    version: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        product_line = self.product_line

        interval = self.interval.value

        price_minor = self.price_minor

        currency = self.currency

        status = self.status.value

        sites_included: int | None | Unset
        if isinstance(self.sites_included, Unset):
            sites_included = UNSET
        else:
            sites_included = self.sites_included

        disk_gb: int | None | Unset
        if isinstance(self.disk_gb, Unset):
            disk_gb = UNSET
        else:
            disk_gb = self.disk_gb

        bandwidth_tb: int | None | Unset
        if isinstance(self.bandwidth_tb, Unset):
            bandwidth_tb = UNSET
        else:
            bandwidth_tb = self.bandwidth_tb

        mailboxes: int | None | Unset
        if isinstance(self.mailboxes, Unset):
            mailboxes = UNSET
        else:
            mailboxes = self.mailboxes

        features: list[str] | Unset = UNSET
        if not isinstance(self.features, Unset):
            features = self.features

        trial_days: int | None | Unset
        if isinstance(self.trial_days, Unset):
            trial_days = UNSET
        else:
            trial_days = self.trial_days

        version = self.version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "product_line": product_line,
                "interval": interval,
                "price_minor": price_minor,
                "currency": currency,
                "status": status,
            }
        )
        if sites_included is not UNSET:
            field_dict["sites_included"] = sites_included
        if disk_gb is not UNSET:
            field_dict["disk_gb"] = disk_gb
        if bandwidth_tb is not UNSET:
            field_dict["bandwidth_tb"] = bandwidth_tb
        if mailboxes is not UNSET:
            field_dict["mailboxes"] = mailboxes
        if features is not UNSET:
            field_dict["features"] = features
        if trial_days is not UNSET:
            field_dict["trial_days"] = trial_days
        if version is not UNSET:
            field_dict["version"] = version

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        product_line = d.pop("product_line")

        interval = AdminPlanInterval(d.pop("interval"))

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        status = AdminPlanStatus(d.pop("status"))

        def _parse_sites_included(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        sites_included = _parse_sites_included(d.pop("sites_included", UNSET))

        def _parse_disk_gb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        disk_gb = _parse_disk_gb(d.pop("disk_gb", UNSET))

        def _parse_bandwidth_tb(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        bandwidth_tb = _parse_bandwidth_tb(d.pop("bandwidth_tb", UNSET))

        def _parse_mailboxes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        mailboxes = _parse_mailboxes(d.pop("mailboxes", UNSET))

        features = cast(list[str], d.pop("features", UNSET))

        def _parse_trial_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        trial_days = _parse_trial_days(d.pop("trial_days", UNSET))

        version = d.pop("version", UNSET)

        admin_plan = cls(
            code=code,
            name=name,
            product_line=product_line,
            interval=interval,
            price_minor=price_minor,
            currency=currency,
            status=status,
            sites_included=sites_included,
            disk_gb=disk_gb,
            bandwidth_tb=bandwidth_tb,
            mailboxes=mailboxes,
            features=features,
            trial_days=trial_days,
            version=version,
        )

        admin_plan.additional_properties = d
        return admin_plan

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
