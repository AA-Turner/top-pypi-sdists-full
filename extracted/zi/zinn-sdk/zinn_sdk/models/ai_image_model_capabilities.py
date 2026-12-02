from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AiImageModelCapabilities")


@_attrs_define
class AiImageModelCapabilities:
    """What one provider will actually honour. ⛔ Every field defaults to the conservative answer, so an adapter that
    forgets to declare something under-promises rather than over-promises — a capability table whose default is "yes"
    lies about the next provider somebody adds.

        Attributes:
            controls_shape (bool | Unset): Whether the aspect ratio or pixel size can be controlled at all.
            max_images (int | Unset): Most images one request may ask for.
            controls_output_format (bool | Unset):
            controls_moderation (bool | Unset): Whether the provider exposes a moderation strictness dial we can set.
            rewrites_prompt (bool | Unset): Whether the provider rewrites the prompt before drawing. Not a fault — a fact
                the customer should know, because it explains an image that does not match the words they typed.
            lists_models (bool | Unset): Whether the provider publishes a model listing the nightly refresh can read.
                `false` for xAI, which publishes none — which is why an absent listing never retires a row.
    """

    controls_shape: bool | Unset = UNSET
    max_images: int | Unset = UNSET
    controls_output_format: bool | Unset = UNSET
    controls_moderation: bool | Unset = UNSET
    rewrites_prompt: bool | Unset = UNSET
    lists_models: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        controls_shape = self.controls_shape

        max_images = self.max_images

        controls_output_format = self.controls_output_format

        controls_moderation = self.controls_moderation

        rewrites_prompt = self.rewrites_prompt

        lists_models = self.lists_models

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if controls_shape is not UNSET:
            field_dict["controls_shape"] = controls_shape
        if max_images is not UNSET:
            field_dict["max_images"] = max_images
        if controls_output_format is not UNSET:
            field_dict["controls_output_format"] = controls_output_format
        if controls_moderation is not UNSET:
            field_dict["controls_moderation"] = controls_moderation
        if rewrites_prompt is not UNSET:
            field_dict["rewrites_prompt"] = rewrites_prompt
        if lists_models is not UNSET:
            field_dict["lists_models"] = lists_models

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        controls_shape = d.pop("controls_shape", UNSET)

        max_images = d.pop("max_images", UNSET)

        controls_output_format = d.pop("controls_output_format", UNSET)

        controls_moderation = d.pop("controls_moderation", UNSET)

        rewrites_prompt = d.pop("rewrites_prompt", UNSET)

        lists_models = d.pop("lists_models", UNSET)

        ai_image_model_capabilities = cls(
            controls_shape=controls_shape,
            max_images=max_images,
            controls_output_format=controls_output_format,
            controls_moderation=controls_moderation,
            rewrites_prompt=rewrites_prompt,
            lists_models=lists_models,
        )

        ai_image_model_capabilities.additional_properties = d
        return ai_image_model_capabilities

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
