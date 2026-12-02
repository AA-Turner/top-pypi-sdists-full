from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.hosting_code_offer_interval import HostingCodeOfferInterval

T = TypeVar("T", bound="HostingCodeOffer")


@_attrs_define
class HostingCodeOffer:
    """A plugin licence holder's personal hosting code (50% off the first year).

    Attributes:
        code (str):  Example: ZINNHOST-7KQ4M2XA.
        percent_off (int):  Example: 50.
        plans (list[str]): The hosting plan codes the code applies to. Example: ['mainstream_start', 'mainstream_grow'].
        interval (HostingCodeOfferInterval): The code applies to a plan billed yearly, for its first year only.
        usable (bool): Whether the code can still be used.
        status (str): `available`, or why it cannot be used now — the coupon refusal reason (`exhausted` once it has
            been used, `inactive` if it was withdrawn).
        checkout_url (str):
    """

    code: str
    percent_off: int
    plans: list[str]
    interval: HostingCodeOfferInterval
    usable: bool
    status: str
    checkout_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        percent_off = self.percent_off

        plans = self.plans

        interval = self.interval.value

        usable = self.usable

        status = self.status

        checkout_url = self.checkout_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "percent_off": percent_off,
                "plans": plans,
                "interval": interval,
                "usable": usable,
                "status": status,
                "checkout_url": checkout_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        percent_off = d.pop("percent_off")

        plans = cast(list[str], d.pop("plans"))

        interval = HostingCodeOfferInterval(d.pop("interval"))

        usable = d.pop("usable")

        status = d.pop("status")

        checkout_url = d.pop("checkout_url")

        hosting_code_offer = cls(
            code=code,
            percent_off=percent_off,
            plans=plans,
            interval=interval,
            usable=usable,
            status=status,
            checkout_url=checkout_url,
        )

        hosting_code_offer.additional_properties = d
        return hosting_code_offer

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
