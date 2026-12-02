from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LicenceSeatSummary")


@_attrs_define
class LicenceSeatSummary:
    """The fleet-wide roll-up, so the console can badge the tab without walking the rows.

    Attributes:
        products (int):
        ok (int):
        warn (int):
        exhausted (int):
        unrecorded (int):
        blocking_new_host (list[str]): The products that would **refuse** a new **LiteSpeed Enterprise** worker host
            right now — the box shape the fleet actually builds. Named rather than counted: "1 product blocks provisioning"
            tells an operator nothing they can act on. ⛔ REFUSE, not *require*: since #2082 only LiteSpeed can block a
            build, because the three CloudLinux products are issued on demand by the reseller API and never run out. This
            field asked the *required* question until #2234/D13654 and so named all four, telling an operator to buy
            licences by hand that the platform buys itself.
    """

    products: int
    ok: int
    warn: int
    exhausted: int
    unrecorded: int
    blocking_new_host: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        products = self.products

        ok = self.ok

        warn = self.warn

        exhausted = self.exhausted

        unrecorded = self.unrecorded

        blocking_new_host = self.blocking_new_host

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "products": products,
                "ok": ok,
                "warn": warn,
                "exhausted": exhausted,
                "unrecorded": unrecorded,
                "blocking_new_host": blocking_new_host,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        products = d.pop("products")

        ok = d.pop("ok")

        warn = d.pop("warn")

        exhausted = d.pop("exhausted")

        unrecorded = d.pop("unrecorded")

        blocking_new_host = cast(list[str], d.pop("blocking_new_host"))

        licence_seat_summary = cls(
            products=products,
            ok=ok,
            warn=warn,
            exhausted=exhausted,
            unrecorded=unrecorded,
            blocking_new_host=blocking_new_host,
        )

        licence_seat_summary.additional_properties = d
        return licence_seat_summary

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
