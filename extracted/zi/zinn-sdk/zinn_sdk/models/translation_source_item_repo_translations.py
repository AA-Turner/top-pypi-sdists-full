from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TranslationSourceItemRepoTranslations")


@_attrs_define
class TranslationSourceItemRepoTranslations:
    """The repository's committed translations OF THIS `source_text`, locale -> text. Written repo-owned in the same
    transaction as the registration (the same rules as `recordRepoTranslations`: a text that breaks a pinned term
    rendering is refused), so no machine translation is bought for those locales; only the locales absent here are
    machine-translated. Counted in the batch result's `repo_translations`.

    """

    additional_properties: dict[str, str] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        translation_source_item_repo_translations = cls()

        translation_source_item_repo_translations.additional_properties = d
        return translation_source_item_repo_translations

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> str:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: str) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
