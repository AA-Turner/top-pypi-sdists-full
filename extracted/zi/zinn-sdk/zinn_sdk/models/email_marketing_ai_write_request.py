from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_ai_write_request_tone import EmailMarketingAiWriteRequestTone
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingAiWriteRequest")


@_attrs_define
class EmailMarketingAiWriteRequest:
    """
    Attributes:
        brief (str): What the email is about, in the customer's words.
        locale (str | Unset): The language to write in (a BCP 47 tag); defaults to en.
        tone (EmailMarketingAiWriteRequestTone | Unset):  Default: EmailMarketingAiWriteRequestTone.FRIENDLY.
    """

    brief: str
    locale: str | Unset = UNSET
    tone: EmailMarketingAiWriteRequestTone | Unset = EmailMarketingAiWriteRequestTone.FRIENDLY
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brief = self.brief

        locale = self.locale

        tone: str | Unset = UNSET
        if not isinstance(self.tone, Unset):
            tone = self.tone.value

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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        brief = d.pop("brief")

        locale = d.pop("locale", UNSET)

        _tone = d.pop("tone", UNSET)
        tone: EmailMarketingAiWriteRequestTone | Unset
        if isinstance(_tone, Unset):
            tone = UNSET
        else:
            tone = EmailMarketingAiWriteRequestTone(_tone)

        email_marketing_ai_write_request = cls(
            brief=brief,
            locale=locale,
            tone=tone,
        )

        email_marketing_ai_write_request.additional_properties = d
        return email_marketing_ai_write_request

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
