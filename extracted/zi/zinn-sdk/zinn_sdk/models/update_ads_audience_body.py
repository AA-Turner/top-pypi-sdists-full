from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.update_ads_audience_body_consent_ad_personalization import UpdateAdsAudienceBodyConsentAdPersonalization
from ..models.update_ads_audience_body_consent_ad_user_data import UpdateAdsAudienceBodyConsentAdUserData
from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateAdsAudienceBody")


@_attrs_define
class UpdateAdsAudienceBody:
    """
    Attributes:
        name (str | Unset):
        description (str | Unset):
        consent_ad_user_data (UpdateAdsAudienceBodyConsentAdUserData | Unset):
        consent_ad_personalization (UpdateAdsAudienceBodyConsentAdPersonalization | Unset):
        consent_basis (str | Unset):
        accept_terms (bool | Unset):
    """

    name: str | Unset = UNSET
    description: str | Unset = UNSET
    consent_ad_user_data: UpdateAdsAudienceBodyConsentAdUserData | Unset = UNSET
    consent_ad_personalization: UpdateAdsAudienceBodyConsentAdPersonalization | Unset = UNSET
    consent_basis: str | Unset = UNSET
    accept_terms: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        description = self.description

        consent_ad_user_data: str | Unset = UNSET
        if not isinstance(self.consent_ad_user_data, Unset):
            consent_ad_user_data = self.consent_ad_user_data.value

        consent_ad_personalization: str | Unset = UNSET
        if not isinstance(self.consent_ad_personalization, Unset):
            consent_ad_personalization = self.consent_ad_personalization.value

        consent_basis = self.consent_basis

        accept_terms = self.accept_terms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if description is not UNSET:
            field_dict["description"] = description
        if consent_ad_user_data is not UNSET:
            field_dict["consent_ad_user_data"] = consent_ad_user_data
        if consent_ad_personalization is not UNSET:
            field_dict["consent_ad_personalization"] = consent_ad_personalization
        if consent_basis is not UNSET:
            field_dict["consent_basis"] = consent_basis
        if accept_terms is not UNSET:
            field_dict["accept_terms"] = accept_terms

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        description = d.pop("description", UNSET)

        _consent_ad_user_data = d.pop("consent_ad_user_data", UNSET)
        consent_ad_user_data: UpdateAdsAudienceBodyConsentAdUserData | Unset
        if isinstance(_consent_ad_user_data, Unset):
            consent_ad_user_data = UNSET
        else:
            consent_ad_user_data = UpdateAdsAudienceBodyConsentAdUserData(_consent_ad_user_data)

        _consent_ad_personalization = d.pop("consent_ad_personalization", UNSET)
        consent_ad_personalization: UpdateAdsAudienceBodyConsentAdPersonalization | Unset
        if isinstance(_consent_ad_personalization, Unset):
            consent_ad_personalization = UNSET
        else:
            consent_ad_personalization = UpdateAdsAudienceBodyConsentAdPersonalization(_consent_ad_personalization)

        consent_basis = d.pop("consent_basis", UNSET)

        accept_terms = d.pop("accept_terms", UNSET)

        update_ads_audience_body = cls(
            name=name,
            description=description,
            consent_ad_user_data=consent_ad_user_data,
            consent_ad_personalization=consent_ad_personalization,
            consent_basis=consent_basis,
            accept_terms=accept_terms,
        )

        update_ads_audience_body.additional_properties = d
        return update_ads_audience_body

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
