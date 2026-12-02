from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_cart_extra_create_interval import PublicCartExtraCreateInterval
from ..types import UNSET, Unset

T = TypeVar("T", bound="PublicCartExtraCreate")


@_attrs_define
class PublicCartExtraCreate:
    """
    Attributes:
        code (str): The catalogue code of the service being added (`managed_migration`, `site_speedup_standard`, …),
            from `OrderConfig.addons`.

            One field, and deliberately no product line beside it: which addons a basket may buy is a fact about the basket,
            not a claim the client makes. This endpoint is anonymous, so a caller-supplied line would let anybody buy a PBN-
            only addon on any basket.
        interval (PublicCartExtraCreateInterval | Unset): `annual` puts an **SEO tool** in the basket for twelve months
            at V1's yearly saving (D19). The 3-tool bundle is applied across the basket automatically. A `422` on a row with
            no yearly term.
    """

    code: str
    interval: PublicCartExtraCreateInterval | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        interval: str | Unset = UNSET
        if not isinstance(self.interval, Unset):
            interval = self.interval.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
            }
        )
        if interval is not UNSET:
            field_dict["interval"] = interval

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        _interval = d.pop("interval", UNSET)
        interval: PublicCartExtraCreateInterval | Unset
        if isinstance(_interval, Unset):
            interval = UNSET
        else:
            interval = PublicCartExtraCreateInterval(_interval)

        public_cart_extra_create = cls(
            code=code,
            interval=interval,
        )

        public_cart_extra_create.additional_properties = d
        return public_cart_extra_create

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
