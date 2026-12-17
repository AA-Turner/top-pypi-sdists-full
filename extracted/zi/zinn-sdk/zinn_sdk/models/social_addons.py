from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.social_addons_limits_item import SocialAddonsLimitsItem
    from ..models.social_addons_offers_item import SocialAddonsOffersItem
    from ..models.social_addons_owned_item import SocialAddonsOwnedItem


T = TypeVar("T", bound="SocialAddons")


@_attrs_define
class SocialAddons:
    """
    Attributes:
        org_id (UUID):
        plan_code (str):
        plan_name (str):
        source (str): plan, trial, free, hosting, staff or none
        limits (list[SocialAddonsLimitsItem]):
        offers (list[SocialAddonsOffersItem]):
        owned (list[SocialAddonsOwnedItem]):
    """

    org_id: UUID
    plan_code: str
    plan_name: str
    source: str
    limits: list[SocialAddonsLimitsItem]
    offers: list[SocialAddonsOffersItem]
    owned: list[SocialAddonsOwnedItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        plan_code = self.plan_code

        plan_name = self.plan_name

        source = self.source

        limits = []
        for limits_item_data in self.limits:
            limits_item = limits_item_data.to_dict()
            limits.append(limits_item)

        offers = []
        for offers_item_data in self.offers:
            offers_item = offers_item_data.to_dict()
            offers.append(offers_item)

        owned = []
        for owned_item_data in self.owned:
            owned_item = owned_item_data.to_dict()
            owned.append(owned_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "plan_code": plan_code,
                "plan_name": plan_name,
                "source": source,
                "limits": limits,
                "offers": offers,
                "owned": owned,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_addons_limits_item import SocialAddonsLimitsItem  # noqa: PLC0415
        from ..models.social_addons_offers_item import SocialAddonsOffersItem  # noqa: PLC0415
        from ..models.social_addons_owned_item import SocialAddonsOwnedItem  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        source = d.pop("source")

        limits = []
        _limits = d.pop("limits")
        for limits_item_data in _limits:
            limits_item = SocialAddonsLimitsItem.from_dict(limits_item_data)

            limits.append(limits_item)

        offers = []
        _offers = d.pop("offers")
        for offers_item_data in _offers:
            offers_item = SocialAddonsOffersItem.from_dict(offers_item_data)

            offers.append(offers_item)

        owned = []
        _owned = d.pop("owned")
        for owned_item_data in _owned:
            owned_item = SocialAddonsOwnedItem.from_dict(owned_item_data)

            owned.append(owned_item)

        social_addons = cls(
            org_id=org_id,
            plan_code=plan_code,
            plan_name=plan_name,
            source=source,
            limits=limits,
            offers=offers,
            owned=owned,
        )

        social_addons.additional_properties = d
        return social_addons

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
