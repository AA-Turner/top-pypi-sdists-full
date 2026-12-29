from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeOffer")


@_attrs_define
class ComputeOffer:
    """
    Attributes:
        plan_code (str): The plan to order it under.
        provider (str): The platform id to send as the order's `provider`.
        spec (str): The offer's machine id, sent back as given to order it. ⛔⛔ An opaque `sz-…` id on a customer
            response (SUPPLYCHK: a supplier's machine code names the supplier, and server suppliers are never shown to
            customers).
        zone (str):
        city (str):
        label (str): The machine's own hardware lines.
        ram_gb (int | None):
        disk_gb (int | None):
        monthly_minor (int): Our monthly price, integer minor units of `currency`.
        setup_minor (int): The one-off setup fee, passed on at cost, minor units.
        currency (str):
        metered_minor (int | None): The most an hourly order of this machine draws from the balance in a month, integer
            minor units of `metered_currency`. `null` when that currency has no rate on file: the machine cannot be ordered
            by the hour then.
        metered_setup_minor (int | None): The one-off setup fee of an hourly order, integer minor units of
            `metered_currency`. `null` when that currency has no rate on file.
        metered_currency (str): The account's own currency, the one an hourly order is billed in.
    """

    plan_code: str
    provider: str
    spec: str
    zone: str
    city: str
    label: str
    ram_gb: int | None
    disk_gb: int | None
    monthly_minor: int
    setup_minor: int
    currency: str
    metered_minor: int | None
    metered_setup_minor: int | None
    metered_currency: str

    def to_dict(self) -> dict[str, Any]:
        plan_code = self.plan_code

        provider = self.provider

        spec = self.spec

        zone = self.zone

        city = self.city

        label = self.label

        ram_gb: int | None
        ram_gb = self.ram_gb

        disk_gb: int | None
        disk_gb = self.disk_gb

        monthly_minor = self.monthly_minor

        setup_minor = self.setup_minor

        currency = self.currency

        metered_minor: int | None
        metered_minor = self.metered_minor

        metered_setup_minor: int | None
        metered_setup_minor = self.metered_setup_minor

        metered_currency = self.metered_currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan_code": plan_code,
                "provider": provider,
                "spec": spec,
                "zone": zone,
                "city": city,
                "label": label,
                "ram_gb": ram_gb,
                "disk_gb": disk_gb,
                "monthly_minor": monthly_minor,
                "setup_minor": setup_minor,
                "currency": currency,
                "metered_minor": metered_minor,
                "metered_setup_minor": metered_setup_minor,
                "metered_currency": metered_currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_code = d.pop("plan_code")

        provider = d.pop("provider")

        spec = d.pop("spec")

        zone = d.pop("zone")

        city = d.pop("city")

        label = d.pop("label")

        def _parse_ram_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ram_gb = _parse_ram_gb(d.pop("ram_gb"))

        def _parse_disk_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        disk_gb = _parse_disk_gb(d.pop("disk_gb"))

        monthly_minor = d.pop("monthly_minor")

        setup_minor = d.pop("setup_minor")

        currency = d.pop("currency")

        def _parse_metered_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        metered_minor = _parse_metered_minor(d.pop("metered_minor"))

        def _parse_metered_setup_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        metered_setup_minor = _parse_metered_setup_minor(d.pop("metered_setup_minor"))

        metered_currency = d.pop("metered_currency")

        compute_offer = cls(
            plan_code=plan_code,
            provider=provider,
            spec=spec,
            zone=zone,
            city=city,
            label=label,
            ram_gb=ram_gb,
            disk_gb=disk_gb,
            monthly_minor=monthly_minor,
            setup_minor=setup_minor,
            currency=currency,
            metered_minor=metered_minor,
            metered_setup_minor=metered_setup_minor,
            metered_currency=metered_currency,
        )

        return compute_offer
