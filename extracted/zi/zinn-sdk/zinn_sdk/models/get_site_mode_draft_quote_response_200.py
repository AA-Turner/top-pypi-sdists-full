from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="GetSiteModeDraftQuoteResponse200")


@_attrs_define
class GetSiteModeDraftQuoteResponse200:
    """
    Attributes:
        allowed (bool):
        trial (bool):
        max_charge_usd_micros (int):
        refusal (str):
    """

    allowed: bool
    trial: bool
    max_charge_usd_micros: int
    refusal: str

    def to_dict(self) -> dict[str, Any]:
        allowed = self.allowed

        trial = self.trial

        max_charge_usd_micros = self.max_charge_usd_micros

        refusal = self.refusal

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "allowed": allowed,
                "trial": trial,
                "max_charge_usd_micros": max_charge_usd_micros,
                "refusal": refusal,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        allowed = d.pop("allowed")

        trial = d.pop("trial")

        max_charge_usd_micros = d.pop("max_charge_usd_micros")

        refusal = d.pop("refusal")

        get_site_mode_draft_quote_response_200 = cls(
            allowed=allowed,
            trial=trial,
            max_charge_usd_micros=max_charge_usd_micros,
            refusal=refusal,
        )

        return get_site_mode_draft_quote_response_200
