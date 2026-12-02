from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.signup_start_request_intent import SignupStartRequestIntent
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.signup_start_request_attribution import SignupStartRequestAttribution


T = TypeVar("T", bound="SignupStartRequest")


@_attrs_define
class SignupStartRequest:
    """
    Attributes:
        email (str):
        country (str): The billing country (ISO 3166-1 alpha-2, any case; stored uppercase). Required: the organisation
            the first sign-in creates is born with it on its billing profile. Example: GB.
        locale (str | Unset): The language the mail is written in and the account is created with. Default: 'en'.
        intent (SignupStartRequestIntent | Unset):  Default: SignupStartRequestIntent.REGISTER.
        plan (str | Unset): The plan the person picked on the public site, carried to the dashboard. Default: ''.
        trial (str | Unset): The trial the person picked on the public site, carried to the dashboard. Default: ''.
        marketing_opt_out (bool | Unset): Ticked "do not send me marketing email"; stored on the account. Default:
            False.
        attribution (SignupStartRequestAttribution | Unset): Where the visitor came from, as the sign-up page's browser
            captured it (the `touch` shape of `/v1/me/acquisition-touch`, same kept keys; others are dropped). Kept on the
            sign-up so that when the confirm link is opened in another browser, which can only report Direct, the account
            still records this source (ATTRIB-R1, docs/750 §2).
    """

    email: str
    country: str
    locale: str | Unset = "en"
    intent: SignupStartRequestIntent | Unset = SignupStartRequestIntent.REGISTER
    plan: str | Unset = ""
    trial: str | Unset = ""
    marketing_opt_out: bool | Unset = False
    attribution: SignupStartRequestAttribution | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        email = self.email

        country = self.country

        locale = self.locale

        intent: str | Unset = UNSET
        if not isinstance(self.intent, Unset):
            intent = self.intent.value

        plan = self.plan

        trial = self.trial

        marketing_opt_out = self.marketing_opt_out

        attribution: dict[str, Any] | Unset = UNSET
        if not isinstance(self.attribution, Unset):
            attribution = self.attribution.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "email": email,
                "country": country,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale
        if intent is not UNSET:
            field_dict["intent"] = intent
        if plan is not UNSET:
            field_dict["plan"] = plan
        if trial is not UNSET:
            field_dict["trial"] = trial
        if marketing_opt_out is not UNSET:
            field_dict["marketing_opt_out"] = marketing_opt_out
        if attribution is not UNSET:
            field_dict["attribution"] = attribution

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.signup_start_request_attribution import SignupStartRequestAttribution  # noqa: PLC0415

        d = dict(src_dict)
        email = d.pop("email")

        country = d.pop("country")

        locale = d.pop("locale", UNSET)

        _intent = d.pop("intent", UNSET)
        intent: SignupStartRequestIntent | Unset
        if isinstance(_intent, Unset):
            intent = UNSET
        else:
            intent = SignupStartRequestIntent(_intent)

        plan = d.pop("plan", UNSET)

        trial = d.pop("trial", UNSET)

        marketing_opt_out = d.pop("marketing_opt_out", UNSET)

        _attribution = d.pop("attribution", UNSET)
        attribution: SignupStartRequestAttribution | Unset
        if isinstance(_attribution, Unset):
            attribution = UNSET
        else:
            attribution = SignupStartRequestAttribution.from_dict(_attribution)

        signup_start_request = cls(
            email=email,
            country=country,
            locale=locale,
            intent=intent,
            plan=plan,
            trial=trial,
            marketing_opt_out=marketing_opt_out,
            attribution=attribution,
        )

        return signup_start_request
