from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_image_provider import AiImageProvider
from ..models.generated_image_purpose import GeneratedImagePurpose
from ..types import UNSET, Unset

T = TypeVar("T", bound="GeneratedImage")


@_attrs_define
class GeneratedImage:
    """One image generated for a content post.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purpose (GeneratedImagePurpose): `standalone` is an image the customer asked for directly, from their own
            prompt, with no post anywhere near it. ⛔ It is not a third kind of post image: its bytes live under a different
            storage prefix with a longer life (90 days, against 14 for a post image staged on its way to WordPress), and it
            is reached through `/v1/ai/images/library` rather than through a post.
        provider (AiImageProvider): An image-generation provider. ⛔ Deliberately a different enum from the text
            `provider` on `AiCredential`: Anthropic publishes no image model and xAI publishes no text model we use, so one
            shared enum would offer every customer at least one combination that can be saved and can never work.
        model_id (str):
        created_at (datetime.datetime):
        post_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        prompt (str | Unset):
        revised_prompt (str | Unset): What the provider says it actually drew from, when it tells us. Kept because all
            three may rewrite a prompt and xAI always does — a customer looking at an image that does not match their words
            needs to see what was really asked.
        alt_text (str | Unset): The alt text in the language it was authored in. Localised to the destination site's
            language at publish time (§2.19), not here.
        alt_locale (str | Unset):
        filename (str | Unset): The filename the site stores it under. Derived from the post title, not the image id:
            WordPress uses it as the media slug and it appears in the public image URL.
        content_type (str | Unset):
        byte_size (int | Unset):
        width (int | None | Unset): The pixel width **as returned**, read from the image's own header — not what was
            requested. ⛔ A `200` is a claim that the request was accepted, never that a parameter was honoured: a provider
            that silently ignores the aspect ratio returns a perfectly good image of the wrong shape, and this is what makes
            that visible.

            ⛔ `null` means we could not measure the container — NOT that the image is empty. A `0` would read as a
            measurement, which is the reassuring half of an ambiguity.
        height (int | None | Unset): The pixel height as returned. See `width`.
        published_at (datetime.datetime | None | Unset): When it reached the site. `null` while it is only staged with
            us.
        remote_media_id (str | Unset): The media id the site gave it. ⭐ What makes a retry safe — a second attempt can
            see the image is already there instead of uploading a duplicate into the customer's media library.
    """

    id: UUID
    purpose: GeneratedImagePurpose
    provider: AiImageProvider
    model_id: str
    created_at: datetime.datetime
    post_id: UUID | Unset = UNSET
    prompt: str | Unset = UNSET
    revised_prompt: str | Unset = UNSET
    alt_text: str | Unset = UNSET
    alt_locale: str | Unset = UNSET
    filename: str | Unset = UNSET
    content_type: str | Unset = UNSET
    byte_size: int | Unset = UNSET
    width: int | None | Unset = UNSET
    height: int | None | Unset = UNSET
    published_at: datetime.datetime | None | Unset = UNSET
    remote_media_id: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        purpose = self.purpose.value

        provider = self.provider.value

        model_id = self.model_id

        created_at = self.created_at.isoformat()

        post_id: str | Unset = UNSET
        if not isinstance(self.post_id, Unset):
            post_id = str(self.post_id)

        prompt = self.prompt

        revised_prompt = self.revised_prompt

        alt_text = self.alt_text

        alt_locale = self.alt_locale

        filename = self.filename

        content_type = self.content_type

        byte_size = self.byte_size

        width: int | None | Unset
        if isinstance(self.width, Unset):
            width = UNSET
        else:
            width = self.width

        height: int | None | Unset
        if isinstance(self.height, Unset):
            height = UNSET
        else:
            height = self.height

        published_at: None | str | Unset
        if isinstance(self.published_at, Unset):
            published_at = UNSET
        elif isinstance(self.published_at, datetime.datetime):
            published_at = self.published_at.isoformat()
        else:
            published_at = self.published_at

        remote_media_id = self.remote_media_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "purpose": purpose,
                "provider": provider,
                "model_id": model_id,
                "created_at": created_at,
            }
        )
        if post_id is not UNSET:
            field_dict["post_id"] = post_id
        if prompt is not UNSET:
            field_dict["prompt"] = prompt
        if revised_prompt is not UNSET:
            field_dict["revised_prompt"] = revised_prompt
        if alt_text is not UNSET:
            field_dict["alt_text"] = alt_text
        if alt_locale is not UNSET:
            field_dict["alt_locale"] = alt_locale
        if filename is not UNSET:
            field_dict["filename"] = filename
        if content_type is not UNSET:
            field_dict["content_type"] = content_type
        if byte_size is not UNSET:
            field_dict["byte_size"] = byte_size
        if width is not UNSET:
            field_dict["width"] = width
        if height is not UNSET:
            field_dict["height"] = height
        if published_at is not UNSET:
            field_dict["published_at"] = published_at
        if remote_media_id is not UNSET:
            field_dict["remote_media_id"] = remote_media_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        purpose = GeneratedImagePurpose(d.pop("purpose"))

        provider = AiImageProvider(d.pop("provider"))

        model_id = d.pop("model_id")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        _post_id = d.pop("post_id", UNSET)
        post_id: UUID | Unset
        if isinstance(_post_id, Unset):
            post_id = UNSET
        else:
            post_id = UUID(_post_id)

        prompt = d.pop("prompt", UNSET)

        revised_prompt = d.pop("revised_prompt", UNSET)

        alt_text = d.pop("alt_text", UNSET)

        alt_locale = d.pop("alt_locale", UNSET)

        filename = d.pop("filename", UNSET)

        content_type = d.pop("content_type", UNSET)

        byte_size = d.pop("byte_size", UNSET)

        def _parse_width(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        width = _parse_width(d.pop("width", UNSET))

        def _parse_height(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        height = _parse_height(d.pop("height", UNSET))

        def _parse_published_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                published_at_type_0 = datetime.datetime.fromisoformat(data)

                return published_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        published_at = _parse_published_at(d.pop("published_at", UNSET))

        remote_media_id = d.pop("remote_media_id", UNSET)

        generated_image = cls(
            id=id,
            purpose=purpose,
            provider=provider,
            model_id=model_id,
            created_at=created_at,
            post_id=post_id,
            prompt=prompt,
            revised_prompt=revised_prompt,
            alt_text=alt_text,
            alt_locale=alt_locale,
            filename=filename,
            content_type=content_type,
            byte_size=byte_size,
            width=width,
            height=height,
            published_at=published_at,
            remote_media_id=remote_media_id,
        )

        generated_image.additional_properties = d
        return generated_image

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
