from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteTranslationSourceField")


@_attrs_define
class SiteTranslationSourceField:
    """One translatable field of one document.

    Attributes:
        name (str): Stable within its document and stored verbatim. A renamed field is a retire plus a register, and
            pays for the words again. Example: meta_title.
        text (str): The source text. A blank or whitespace-only value is dropped, not registered.
        is_html (bool | Unset): Translate tag-aware. True for a body or a product short description. Default: False.
        is_slug (bool | Unset): Apply URL-safety rules instead of prose rules. True for a post or term slug — without it
            a translated sentence, spaces and all, would land in a live URL. Default: False.
    """

    name: str
    text: str
    is_html: bool | Unset = False
    is_slug: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        text = self.text

        is_html = self.is_html

        is_slug = self.is_slug

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "text": text,
            }
        )
        if is_html is not UNSET:
            field_dict["is_html"] = is_html
        if is_slug is not UNSET:
            field_dict["is_slug"] = is_slug

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        text = d.pop("text")

        is_html = d.pop("is_html", UNSET)

        is_slug = d.pop("is_slug", UNSET)

        site_translation_source_field = cls(
            name=name,
            text=text,
            is_html=is_html,
            is_slug=is_slug,
        )

        return site_translation_source_field
