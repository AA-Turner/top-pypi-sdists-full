from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.translation_surface import TranslationSurface
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.translation_source_item_repo_translations import TranslationSourceItemRepoTranslations


T = TypeVar("T", bound="TranslationSourceItem")


@_attrs_define
class TranslationSourceItem:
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
        source_text (str): The source-locale text to translate. May be empty to clear a field.
        source_locale (str | Unset): BCP-47 / ISO locale code from the language registry (docs/28). Example: en.
        is_html (bool | Unset): Translate tag-aware, preserving markup. Set for rich-text/body fields; leave `false` for
            plain strings, titles and slugs. Default: False.
        repo_translations (TranslationSourceItemRepoTranslations | Unset): The repository's committed translations OF
            THIS `source_text`, locale -> text. Written repo-owned in the same transaction as the registration (the same
            rules as `recordRepoTranslations`: a text that breaks a pinned term rendering is refused), so no machine
            translation is bought for those locales; only the locales absent here are machine-translated. Counted in the
            batch result's `repo_translations`.
    """

    surface: TranslationSurface
    object_ref: str
    field: str
    source_text: str
    source_locale: str | Unset = UNSET
    is_html: bool | Unset = False
    repo_translations: TranslationSourceItemRepoTranslations | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        surface = self.surface.value

        object_ref = self.object_ref

        field = self.field

        source_text = self.source_text

        source_locale = self.source_locale

        is_html = self.is_html

        repo_translations: dict[str, Any] | Unset = UNSET
        if not isinstance(self.repo_translations, Unset):
            repo_translations = self.repo_translations.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "surface": surface,
                "object_ref": object_ref,
                "field": field,
                "source_text": source_text,
            }
        )
        if source_locale is not UNSET:
            field_dict["source_locale"] = source_locale
        if is_html is not UNSET:
            field_dict["is_html"] = is_html
        if repo_translations is not UNSET:
            field_dict["repo_translations"] = repo_translations

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.translation_source_item_repo_translations import TranslationSourceItemRepoTranslations  # noqa: PLC0415

        d = dict(src_dict)
        surface = TranslationSurface(d.pop("surface"))

        object_ref = d.pop("object_ref")

        field = d.pop("field")

        source_text = d.pop("source_text")

        source_locale = d.pop("source_locale", UNSET)

        is_html = d.pop("is_html", UNSET)

        _repo_translations = d.pop("repo_translations", UNSET)
        repo_translations: TranslationSourceItemRepoTranslations | Unset
        if isinstance(_repo_translations, Unset):
            repo_translations = UNSET
        else:
            repo_translations = TranslationSourceItemRepoTranslations.from_dict(_repo_translations)

        translation_source_item = cls(
            surface=surface,
            object_ref=object_ref,
            field=field,
            source_text=source_text,
            source_locale=source_locale,
            is_html=is_html,
            repo_translations=repo_translations,
        )

        translation_source_item.additional_properties = d
        return translation_source_item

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
