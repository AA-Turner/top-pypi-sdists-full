from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_person_required_code import SocialPersonRequiredCode

T = TypeVar("T", bound="SocialPersonRequired")


@_attrs_define
class SocialPersonRequired:
    """Present when a YouTube post was saved but waits. YouTube asks for a person's approval of every video, so a post made
    by an API key, an AI agent, a feed or a webhook goes out only after someone signed in to the account approves it at
    `url`.

        Attributes:
            code (SocialPersonRequiredCode):
            message (str):
            url (str):
    """

    code: SocialPersonRequiredCode
    message: str
    url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        message = self.message

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "message": message,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = SocialPersonRequiredCode(d.pop("code"))

        message = d.pop("message")

        url = d.pop("url")

        social_person_required = cls(
            code=code,
            message=message,
            url=url,
        )

        social_person_required.additional_properties = d
        return social_person_required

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
