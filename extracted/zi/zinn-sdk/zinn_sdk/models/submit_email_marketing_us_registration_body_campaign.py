from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.submit_email_marketing_us_registration_body_campaign_usecase import (
    SubmitEmailMarketingUsRegistrationBodyCampaignUsecase,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="SubmitEmailMarketingUsRegistrationBodyCampaign")


@_attrs_define
class SubmitEmailMarketingUsRegistrationBodyCampaign:
    """
    Attributes:
        usecase (SubmitEmailMarketingUsRegistrationBodyCampaignUsecase):
        description (str):
        message_flow (str): How a person opts in to these texts (where, what they agree to).
        sample1 (str):
        sample2 (str):
        help_message (str):
        optout_message (str):
        privacy_policy_link (str):
        terms_accepted (bool):
        terms_link (str | Unset):
        embedded_link (bool | Unset):  Default: False.
        embedded_phone (bool | Unset):  Default: False.
        age_gated (bool | Unset):  Default: False.
    """

    usecase: SubmitEmailMarketingUsRegistrationBodyCampaignUsecase
    description: str
    message_flow: str
    sample1: str
    sample2: str
    help_message: str
    optout_message: str
    privacy_policy_link: str
    terms_accepted: bool
    terms_link: str | Unset = UNSET
    embedded_link: bool | Unset = False
    embedded_phone: bool | Unset = False
    age_gated: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        usecase = self.usecase.value

        description = self.description

        message_flow = self.message_flow

        sample1 = self.sample1

        sample2 = self.sample2

        help_message = self.help_message

        optout_message = self.optout_message

        privacy_policy_link = self.privacy_policy_link

        terms_accepted = self.terms_accepted

        terms_link = self.terms_link

        embedded_link = self.embedded_link

        embedded_phone = self.embedded_phone

        age_gated = self.age_gated

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "usecase": usecase,
                "description": description,
                "message_flow": message_flow,
                "sample1": sample1,
                "sample2": sample2,
                "help_message": help_message,
                "optout_message": optout_message,
                "privacy_policy_link": privacy_policy_link,
                "terms_accepted": terms_accepted,
            }
        )
        if terms_link is not UNSET:
            field_dict["terms_link"] = terms_link
        if embedded_link is not UNSET:
            field_dict["embedded_link"] = embedded_link
        if embedded_phone is not UNSET:
            field_dict["embedded_phone"] = embedded_phone
        if age_gated is not UNSET:
            field_dict["age_gated"] = age_gated

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        usecase = SubmitEmailMarketingUsRegistrationBodyCampaignUsecase(d.pop("usecase"))

        description = d.pop("description")

        message_flow = d.pop("message_flow")

        sample1 = d.pop("sample1")

        sample2 = d.pop("sample2")

        help_message = d.pop("help_message")

        optout_message = d.pop("optout_message")

        privacy_policy_link = d.pop("privacy_policy_link")

        terms_accepted = d.pop("terms_accepted")

        terms_link = d.pop("terms_link", UNSET)

        embedded_link = d.pop("embedded_link", UNSET)

        embedded_phone = d.pop("embedded_phone", UNSET)

        age_gated = d.pop("age_gated", UNSET)

        submit_email_marketing_us_registration_body_campaign = cls(
            usecase=usecase,
            description=description,
            message_flow=message_flow,
            sample1=sample1,
            sample2=sample2,
            help_message=help_message,
            optout_message=optout_message,
            privacy_policy_link=privacy_policy_link,
            terms_accepted=terms_accepted,
            terms_link=terms_link,
            embedded_link=embedded_link,
            embedded_phone=embedded_phone,
            age_gated=age_gated,
        )

        return submit_email_marketing_us_registration_body_campaign
