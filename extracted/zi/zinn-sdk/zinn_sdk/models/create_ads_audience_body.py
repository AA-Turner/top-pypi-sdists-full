from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.create_ads_audience_body_consent_ad_personalization import CreateAdsAudienceBodyConsentAdPersonalization
from ..models.create_ads_audience_body_consent_ad_user_data import CreateAdsAudienceBodyConsentAdUserData
from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateAdsAudienceBody")


@_attrs_define
class CreateAdsAudienceBody:
    """
    Attributes:
        name (str):
        consent_ad_user_data (CreateAdsAudienceBodyConsentAdUserData):
        consent_ad_personalization (CreateAdsAudienceBodyConsentAdPersonalization):
        consent_basis (str): How the consent was collected, in the customer's words.
        accept_terms (bool): The customer accepts Google's Customer Match terms for this account.
        description (str | Unset):
    """

    name: str
    consent_ad_user_data: CreateAdsAudienceBodyConsentAdUserData
    consent_ad_personalization: CreateAdsAudienceBodyConsentAdPersonalization
    consent_basis: str
    accept_terms: bool
    description: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        consent_ad_user_data = self.consent_ad_user_data.value

        consent_ad_personalization = self.consent_ad_personalization.value

        consent_basis = self.consent_basis

        accept_terms = self.accept_terms

        description = self.description

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "consent_ad_user_data": consent_ad_user_data,
                "consent_ad_personalization": consent_ad_personalization,
                "consent_basis": consent_basis,
                "accept_terms": accept_terms,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        consent_ad_user_data = CreateAdsAudienceBodyConsentAdUserData(d.pop("consent_ad_user_data"))

        consent_ad_personalization = CreateAdsAudienceBodyConsentAdPersonalization(d.pop("consent_ad_personalization"))

        consent_basis = d.pop("consent_basis")

        accept_terms = d.pop("accept_terms")

        description = d.pop("description", UNSET)

        create_ads_audience_body = cls(
            name=name,
            consent_ad_user_data=consent_ad_user_data,
            consent_ad_personalization=consent_ad_personalization,
            consent_basis=consent_basis,
            accept_terms=accept_terms,
            description=description,
        )

        create_ads_audience_body.additional_properties = d
        return create_ads_audience_body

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
