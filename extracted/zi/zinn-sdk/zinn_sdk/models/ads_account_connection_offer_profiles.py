from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_account_connection_offer_profiles_additional_property import (
        AdsAccountConnectionOfferProfilesAdditionalProperty,
    )


T = TypeVar("T", bound="AdsAccountConnectionOfferProfiles")


@_attrs_define
class AdsAccountConnectionOfferProfiles:
    """OFFERFIT (docs/1006.d/features/za-261-offerfit.md): per Google campaign id, what the campaign sells. `auto` is the
    profile the daily audit read from its ads, keywords and landing pages (null until the first audit); `edit` is the
    customer's own words, which win when present. Every search and own keyword is judged against the profile in force: a
    search judged off it is blocked EXACT from its first click, an off-offer keyword, a tighter match type and a PHRASE
    negative are one-click proposals.

    """

    additional_properties: dict[str, AdsAccountConnectionOfferProfilesAdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_account_connection_offer_profiles_additional_property import (
            AdsAccountConnectionOfferProfilesAdditionalProperty,  # noqa: PLC0415
        )

        d = dict(src_dict)
        ads_account_connection_offer_profiles = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = AdsAccountConnectionOfferProfilesAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        ads_account_connection_offer_profiles.additional_properties = additional_properties
        return ads_account_connection_offer_profiles

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> AdsAccountConnectionOfferProfilesAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: AdsAccountConnectionOfferProfilesAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
