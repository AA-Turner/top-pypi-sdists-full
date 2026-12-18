from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_step_ai_draft_request_tone import EmailMarketingColdStepAiDraftRequestTone
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdStepAiDraftRequest")


@_attrs_define
class EmailMarketingColdStepAiDraftRequest:
    """
    Attributes:
        brief (str): What the step should say, in the customer's words.
        locale (str | Unset): The language to write in (a BCP 47 tag); defaults to en.
        tone (EmailMarketingColdStepAiDraftRequestTone | Unset):  Default:
            EmailMarketingColdStepAiDraftRequestTone.FRIENDLY.
        variants (int | Unset): How many variants (A-E) to write. Default: 2.
        follow_up (bool | Unset): A later step that replies in the same thread (the subject may be empty). Default:
            False.
    """

    brief: str
    locale: str | Unset = UNSET
    tone: EmailMarketingColdStepAiDraftRequestTone | Unset = EmailMarketingColdStepAiDraftRequestTone.FRIENDLY
    variants: int | Unset = 2
    follow_up: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brief = self.brief

        locale = self.locale

        tone: str | Unset = UNSET
        if not isinstance(self.tone, Unset):
            tone = self.tone.value

        variants = self.variants

        follow_up = self.follow_up

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "brief": brief,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale
        if tone is not UNSET:
            field_dict["tone"] = tone
        if variants is not UNSET:
            field_dict["variants"] = variants
        if follow_up is not UNSET:
            field_dict["follow_up"] = follow_up

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        brief = d.pop("brief")

        locale = d.pop("locale", UNSET)

        _tone = d.pop("tone", UNSET)
        tone: EmailMarketingColdStepAiDraftRequestTone | Unset
        if isinstance(_tone, Unset):
            tone = UNSET
        else:
            tone = EmailMarketingColdStepAiDraftRequestTone(_tone)

        variants = d.pop("variants", UNSET)

        follow_up = d.pop("follow_up", UNSET)

        email_marketing_cold_step_ai_draft_request = cls(
            brief=brief,
            locale=locale,
            tone=tone,
            variants=variants,
            follow_up=follow_up,
        )

        email_marketing_cold_step_ai_draft_request.additional_properties = d
        return email_marketing_cold_step_ai_draft_request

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
