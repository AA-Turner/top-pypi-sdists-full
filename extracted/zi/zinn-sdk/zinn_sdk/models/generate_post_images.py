from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_image_provider import AiImageProvider
from ..models.generate_post_images_provider_type_1 import GeneratePostImagesProviderType1
from ..types import UNSET, Unset

T = TypeVar("T", bound="GeneratePostImages")


@_attrs_define
class GeneratePostImages:
    """The image policy for one generation run — the same shape a recipe carries.

    Attributes:
        featured (bool | Unset):  Default: True.
        inline_count (int | Unset): ⛔ Bounded at 4. A hundred near-identical stock-looking images across a network **is
            a footprint**, which is the one thing the Footprint-Free line exists to avoid. Default: 1.
        style (str | Unset): Woven into every prompt — "photographic, no text overlay, muted palette".
        provider (AiImageProvider | GeneratePostImagesProviderType1 | Unset): Leave empty to let the platform choose.
        model (str | Unset): A specific `model_id` to pin, or empty to follow the provider's default.
        target_locale (str | Unset): The language the post will be published in, so alt text is localised to the
            **site** rather than to the dashboard's UI locale.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
    """

    featured: bool | Unset = True
    inline_count: int | Unset = 1
    style: str | Unset = UNSET
    provider: AiImageProvider | GeneratePostImagesProviderType1 | Unset = UNSET
    model: str | Unset = UNSET
    target_locale: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        featured = self.featured

        inline_count = self.inline_count

        style = self.style

        provider: str | Unset
        if isinstance(self.provider, Unset):
            provider = UNSET
        elif isinstance(self.provider, AiImageProvider):
            provider = self.provider.value
        else:
            provider = self.provider.value

        model = self.model

        target_locale = self.target_locale

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if featured is not UNSET:
            field_dict["featured"] = featured
        if inline_count is not UNSET:
            field_dict["inline_count"] = inline_count
        if style is not UNSET:
            field_dict["style"] = style
        if provider is not UNSET:
            field_dict["provider"] = provider
        if model is not UNSET:
            field_dict["model"] = model
        if target_locale is not UNSET:
            field_dict["target_locale"] = target_locale
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        featured = d.pop("featured", UNSET)

        inline_count = d.pop("inline_count", UNSET)

        style = d.pop("style", UNSET)

        def _parse_provider(data: object) -> AiImageProvider | GeneratePostImagesProviderType1 | Unset:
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
            provider_type_1 = GeneratePostImagesProviderType1(data)

            return provider_type_1

        provider = _parse_provider(d.pop("provider", UNSET))

        model = d.pop("model", UNSET)

        target_locale = d.pop("target_locale", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        generate_post_images = cls(
            featured=featured,
            inline_count=inline_count,
            style=style,
            provider=provider,
            model=model,
            target_locale=target_locale,
            org_id=org_id,
        )

        generate_post_images.additional_properties = d
        return generate_post_images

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
