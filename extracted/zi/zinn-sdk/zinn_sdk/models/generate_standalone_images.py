from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_image_provider import AiImageProvider
from ..models.generate_standalone_images_provider_type_1 import GenerateStandaloneImagesProviderType1
from ..models.generate_standalone_images_shape import GenerateStandaloneImagesShape
from ..types import UNSET, Unset

T = TypeVar("T", bound="GenerateStandaloneImages")


@_attrs_define
class GenerateStandaloneImages:
    """One standalone generation request — the customer's own words.

    Attributes:
        prompt (str): Used **as written**, not rewritten into a template. The only thing added is an instruction to draw
            no lettering, because all three providers render garbled text when asked for words.
        shape (GenerateStandaloneImagesShape | Unset): ⛔ A word, not a pixel pair, and that is a portability property
            rather than a simplification: Google takes an aspect ratio and a size *bucket* and cannot be given `1536x864`;
            OpenAI takes pixels and has no notion of `16:9`. A request in one provider's vocabulary is one the other two
            must guess at, and guessing is how a customer asks for a wide image and quietly gets a square one. Default:
            GenerateStandaloneImagesShape.WIDE.
        count (int | Unset): ⛔ Bounded at 4 so one press cannot spend an unbounded amount of a customer's credit. Four
            is already more variations than anybody picks between. Default: 1.
        style (str | Unset): Appended to the prompt — "photographic, muted palette".
        provider (AiImageProvider | GenerateStandaloneImagesProviderType1 | Unset): Leave empty to let the platform
            choose.
        model (str | Unset): A specific `model_id` to pin, or empty to follow the provider's default.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    prompt: str
    shape: GenerateStandaloneImagesShape | Unset = GenerateStandaloneImagesShape.WIDE
    count: int | Unset = 1
    style: str | Unset = UNSET
    provider: AiImageProvider | GenerateStandaloneImagesProviderType1 | Unset = UNSET
    model: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        prompt = self.prompt

        shape: str | Unset = UNSET
        if not isinstance(self.shape, Unset):
            shape = self.shape.value

        count = self.count

        style = self.style

        provider: str | Unset
        if isinstance(self.provider, Unset):
            provider = UNSET
        elif isinstance(self.provider, AiImageProvider):
            provider = self.provider.value
        else:
            provider = self.provider.value

        model = self.model

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "prompt": prompt,
            }
        )
        if shape is not UNSET:
            field_dict["shape"] = shape
        if count is not UNSET:
            field_dict["count"] = count
        if style is not UNSET:
            field_dict["style"] = style
        if provider is not UNSET:
            field_dict["provider"] = provider
        if model is not UNSET:
            field_dict["model"] = model
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        prompt = d.pop("prompt")

        _shape = d.pop("shape", UNSET)
        shape: GenerateStandaloneImagesShape | Unset
        if isinstance(_shape, Unset):
            shape = UNSET
        else:
            shape = GenerateStandaloneImagesShape(_shape)

        count = d.pop("count", UNSET)

        style = d.pop("style", UNSET)

        def _parse_provider(data: object) -> AiImageProvider | GenerateStandaloneImagesProviderType1 | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                provider_type_0 = AiImageProvider(data)

                return provider_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, str):
                raise TypeError()
            provider_type_1 = GenerateStandaloneImagesProviderType1(data)

            return provider_type_1

        provider = _parse_provider(d.pop("provider", UNSET))

        model = d.pop("model", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        generate_standalone_images = cls(
            prompt=prompt,
            shape=shape,
            count=count,
            style=style,
            provider=provider,
            model=model,
            org_id=org_id,
        )

        generate_standalone_images.additional_properties = d
        return generate_standalone_images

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
