from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_lookup_quota_packs_item import SeoLookupQuotaPacksItem


T = TypeVar("T", bound="SeoLookupQuota")


@_attrs_define
class SeoLookupQuota:
    """The research allowance meter, and what more costs.

    Attributes:
        daily_allowance (int): Lookups included per day. `-1` means unlimited.
        used_today (int): Plan-funded lookups run since midnight UTC.
        remaining (int):
        can_look_up (bool): Whether a lookup would be permitted right now. **Not** the same as `remaining > 0`: a
            suspended or unpaid account may have lookups left and still be refused.
        packs (list[SeoLookupQuotaPacksItem]): Packs of extra lookups available to buy.
        plan_remaining (int | Unset):
        top_up_remaining (int | Unset): Purchased lookups still unspent. These do not expire.
        is_unlimited (bool | Unset):
        in_good_standing (bool | Unset):
    """

    daily_allowance: int
    used_today: int
    remaining: int
    can_look_up: bool
    packs: list[SeoLookupQuotaPacksItem]
    plan_remaining: int | Unset = UNSET
    top_up_remaining: int | Unset = UNSET
    is_unlimited: bool | Unset = UNSET
    in_good_standing: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        daily_allowance = self.daily_allowance

        used_today = self.used_today

        remaining = self.remaining

        can_look_up = self.can_look_up

        packs = []
        for packs_item_data in self.packs:
            packs_item = packs_item_data.to_dict()
            packs.append(packs_item)

        plan_remaining = self.plan_remaining

        top_up_remaining = self.top_up_remaining

        is_unlimited = self.is_unlimited

        in_good_standing = self.in_good_standing

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "daily_allowance": daily_allowance,
                "used_today": used_today,
                "remaining": remaining,
                "can_look_up": can_look_up,
                "packs": packs,
            }
        )
        if plan_remaining is not UNSET:
            field_dict["plan_remaining"] = plan_remaining
        if top_up_remaining is not UNSET:
            field_dict["top_up_remaining"] = top_up_remaining
        if is_unlimited is not UNSET:
            field_dict["is_unlimited"] = is_unlimited
        if in_good_standing is not UNSET:
            field_dict["in_good_standing"] = in_good_standing

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_lookup_quota_packs_item import SeoLookupQuotaPacksItem  # noqa: PLC0415

        d = dict(src_dict)
        daily_allowance = d.pop("daily_allowance")

        used_today = d.pop("used_today")

        remaining = d.pop("remaining")

        can_look_up = d.pop("can_look_up")

        packs = []
        _packs = d.pop("packs")
        for packs_item_data in _packs:
            packs_item = SeoLookupQuotaPacksItem.from_dict(packs_item_data)

            packs.append(packs_item)

        plan_remaining = d.pop("plan_remaining", UNSET)

        top_up_remaining = d.pop("top_up_remaining", UNSET)

        is_unlimited = d.pop("is_unlimited", UNSET)

        in_good_standing = d.pop("in_good_standing", UNSET)

        seo_lookup_quota = cls(
            daily_allowance=daily_allowance,
            used_today=used_today,
            remaining=remaining,
            can_look_up=can_look_up,
            packs=packs,
            plan_remaining=plan_remaining,
            top_up_remaining=top_up_remaining,
            is_unlimited=is_unlimited,
            in_good_standing=in_good_standing,
        )

        seo_lookup_quota.additional_properties = d
        return seo_lookup_quota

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
