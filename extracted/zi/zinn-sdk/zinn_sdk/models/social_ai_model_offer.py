from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialAiModelOffer")


@_attrs_define
class SocialAiModelOffer:
    """
    Attributes:
        key (str): `provider:model`, the value a choice saves.
        provider (str):
        model (str):
        credits_ (int): What one job costs this org; 0 on its own key.
        list_credits (int): ceil(measured cost x markup / credit_usd).
        quality (float): Share of eval cases passed, 0 to 1.
        byo (bool): The org's own key runs this model.
    """

    key: str
    provider: str
    model: str
    credits_: int
    list_credits: int
    quality: float
    byo: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        provider = self.provider

        model = self.model

        credits_ = self.credits_

        list_credits = self.list_credits

        quality = self.quality

        byo = self.byo

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "provider": provider,
                "model": model,
                "credits": credits_,
                "list_credits": list_credits,
                "quality": quality,
                "byo": byo,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        provider = d.pop("provider")

        model = d.pop("model")

        credits_ = d.pop("credits")

        list_credits = d.pop("list_credits")

        quality = d.pop("quality")

        byo = d.pop("byo")

        social_ai_model_offer = cls(
            key=key,
            provider=provider,
            model=model,
            credits_=credits_,
            list_credits=list_credits,
            quality=quality,
            byo=byo,
        )

        social_ai_model_offer.additional_properties = d
        return social_ai_model_offer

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
