from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialAiModelChoiceWrite")


@_attrs_define
class SocialAiModelChoiceWrite:
    """
    Attributes:
        choice (str): `auto` or an offered `provider:model`.
        use_credits_when_key_fails (bool | Unset):  Default: False.
    """

    choice: str
    use_credits_when_key_fails: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        choice = self.choice

        use_credits_when_key_fails = self.use_credits_when_key_fails

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "choice": choice,
            }
        )
        if use_credits_when_key_fails is not UNSET:
            field_dict["use_credits_when_key_fails"] = use_credits_when_key_fails

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        choice = d.pop("choice")

        use_credits_when_key_fails = d.pop("use_credits_when_key_fails", UNSET)

        social_ai_model_choice_write = cls(
            choice=choice,
            use_credits_when_key_fails=use_credits_when_key_fails,
        )

        social_ai_model_choice_write.additional_properties = d
        return social_ai_model_choice_write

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
