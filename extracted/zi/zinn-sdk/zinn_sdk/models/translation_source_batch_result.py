from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.translation_source_batch_result_repo_translations import TranslationSourceBatchResultRepoTranslations
    from ..models.translation_source_result import TranslationSourceResult


T = TypeVar("T", bound="TranslationSourceBatchResult")


@_attrs_define
class TranslationSourceBatchResult:
    """
    Attributes:
        results (list[TranslationSourceResult]): One result per submitted item, in the order submitted.
        retired (list[str] | Unset): Field names `prune` retires, sorted. Empty when `prune` was absent or nothing was
            stale. The delete runs in the background moments after the response (it outgrew a request on a large catalogue).
            Reported rather than assumed: a destructive operation that returns no number is indistinguishable from one that
            did nothing.
        retired_refs (list[str] | Unset): `object_ref`s `prune_namespace` retires, sorted (deleted in the background
            moments after the response). Empty when `prune_namespace` was absent or nothing was dead. Kept separate from
            `retired` on purpose: a count of retired FIELDS and a count of retired DOCUMENTS are different quantities and
            must never be read as one.
        repo_translations (TranslationSourceBatchResultRepoTranslations | Unset): What became of the items'
            `repo_translations`, counted like `recordRepoTranslations`. All zero when none were sent.
    """

    results: list[TranslationSourceResult]
    retired: list[str] | Unset = UNSET
    retired_refs: list[str] | Unset = UNSET
    repo_translations: TranslationSourceBatchResultRepoTranslations | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        results = []
        for results_item_data in self.results:
            results_item = results_item_data.to_dict()
            results.append(results_item)

        retired: list[str] | Unset = UNSET
        if not isinstance(self.retired, Unset):
            retired = self.retired

        retired_refs: list[str] | Unset = UNSET
        if not isinstance(self.retired_refs, Unset):
            retired_refs = self.retired_refs

        repo_translations: dict[str, Any] | Unset = UNSET
        if not isinstance(self.repo_translations, Unset):
            repo_translations = self.repo_translations.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "results": results,
            }
        )
        if retired is not UNSET:
            field_dict["retired"] = retired
        if retired_refs is not UNSET:
            field_dict["retired_refs"] = retired_refs
        if repo_translations is not UNSET:
            field_dict["repo_translations"] = repo_translations

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.translation_source_batch_result_repo_translations import (
            TranslationSourceBatchResultRepoTranslations,  # noqa: PLC0415
        )
        from ..models.translation_source_result import TranslationSourceResult  # noqa: PLC0415

        d = dict(src_dict)
        results = []
        _results = d.pop("results")
        for results_item_data in _results:
            results_item = TranslationSourceResult.from_dict(results_item_data)

            results.append(results_item)

        retired = cast(list[str], d.pop("retired", UNSET))

        retired_refs = cast(list[str], d.pop("retired_refs", UNSET))

        _repo_translations = d.pop("repo_translations", UNSET)
        repo_translations: TranslationSourceBatchResultRepoTranslations | Unset
        if isinstance(_repo_translations, Unset):
            repo_translations = UNSET
        else:
            repo_translations = TranslationSourceBatchResultRepoTranslations.from_dict(_repo_translations)

        translation_source_batch_result = cls(
            results=results,
            retired=retired,
            retired_refs=retired_refs,
            repo_translations=repo_translations,
        )

        translation_source_batch_result.additional_properties = d
        return translation_source_batch_result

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
