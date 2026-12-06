from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputePanelLswsPrice")


@_attrs_define
class ComputePanelLswsPrice:
    """One machine's LiteSpeed Enterprise tier and monthly price.

    Attributes:
        tier (str): The licence tier ordered for this size (e.g. `web_host_enterprise`).
        name (str): The tier's display name.
        vcpus (int):
        amount_minor (int): Monthly price in integer minor units of `currency`.
        currency (str):
    """

    tier: str
    name: str
    vcpus: int
    amount_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        tier = self.tier

        name = self.name

        vcpus = self.vcpus

        amount_minor = self.amount_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tier": tier,
                "name": name,
                "vcpus": vcpus,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tier = d.pop("tier")

        name = d.pop("name")

        vcpus = d.pop("vcpus")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        compute_panel_lsws_price = cls(
            tier=tier,
            name=name,
            vcpus=vcpus,
            amount_minor=amount_minor,
            currency=currency,
        )

        return compute_panel_lsws_price
