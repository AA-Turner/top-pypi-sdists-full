from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.translation_surface import TranslationSurface

T = TypeVar("T", bound="TranslationSourceResult")


@_attrs_define
class TranslationSourceResult:
    """
    Attributes:
        surface (TranslationSurface): What kind of content a source string is. Drives the admin Translation Status
            coverage matrix and lets a caller fetch only the surfaces it renders (docs/28). `admin_ui` is the staff
            console's catalogue and the one surface translated into a SUBSET of the enabled locales — Arabic only, because
            the admin console ships `en` + `ar` (docs/759). Example: page.
        object_ref (str): Opaque reference to the owning entity, conventionally `<kind>:<id>` — e.g.
            `kb_article:0190f1a2-…` or `page:pricing`. The engine never parses it; it is the caller's join key back to its
            own content. Example: page:pricing.
        field (str): Which field of the referenced entity, e.g. `title` or `body`. Example: title.
        content_hash (str): SHA-256 (hex) of the source text. The cache key and the change detector — an unchanged hash
            makes registration a no-op. Example: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855.
        changed (bool): Whether this item actually changed anything. `false` means the source text was already
            registered with this exact hash, so no locale was marked stale and no re-translation was queued.
    """

    surface: TranslationSurface
    object_ref: str
    field: str
    content_hash: str
    changed: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        surface = self.surface.value

        object_ref = self.object_ref

        field = self.field

        content_hash = self.content_hash

        changed = self.changed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "surface": surface,
                "object_ref": object_ref,
                "field": field,
                "content_hash": content_hash,
                "changed": changed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        surface = TranslationSurface(d.pop("surface"))

        object_ref = d.pop("object_ref")

        field = d.pop("field")

        content_hash = d.pop("content_hash")

        changed = d.pop("changed")

        translation_source_result = cls(
            surface=surface,
            object_ref=object_ref,
            field=field,
            content_hash=content_hash,
            changed=changed,
        )

        translation_source_result.additional_properties = d
        return translation_source_result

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
