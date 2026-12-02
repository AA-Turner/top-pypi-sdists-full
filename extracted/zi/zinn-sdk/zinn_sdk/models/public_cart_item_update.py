from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicCartItemUpdate")


@_attrs_define
class PublicCartItemUpdate:
    """Exactly one of `region` (a hosting plan line) or `years` (a domain line).

    Attributes:
        region (str | Unset): A public city slug (`helsinki`) or placement code; `""` = choose for me.
        years (int | Unset): s1014 DOMAINS: a domain line's registration term, within the item's own `allowed_years`
            (the extension's range; one year for a premium name). Out of range is a `422` (`refusal.domains.termNotSold`).
            The price follows; renewals follow the chosen term.
    """

    region: str | Unset = UNSET
    years: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        region = self.region

        years = self.years

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if region is not UNSET:
            field_dict["region"] = region
        if years is not UNSET:
            field_dict["years"] = years

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        region = d.pop("region", UNSET)

        years = d.pop("years", UNSET)

        public_cart_item_update = cls(
            region=region,
            years=years,
        )

        return public_cart_item_update
