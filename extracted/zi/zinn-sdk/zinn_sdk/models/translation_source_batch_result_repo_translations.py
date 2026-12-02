from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TranslationSourceBatchResultRepoTranslations")


@_attrs_define
class TranslationSourceBatchResultRepoTranslations:
    """What became of the items' `repo_translations`, counted like `recordRepoTranslations`. All zero when none were sent.

    Attributes:
        recorded (int):
        unchanged (int):
        stale (int):
        missing (int):
        refused (int):
    """

    recorded: int
    unchanged: int
    stale: int
    missing: int
    refused: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        recorded = self.recorded

        unchanged = self.unchanged

        stale = self.stale

        missing = self.missing

        refused = self.refused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "recorded": recorded,
                "unchanged": unchanged,
                "stale": stale,
                "missing": missing,
                "refused": refused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        recorded = d.pop("recorded")

        unchanged = d.pop("unchanged")

        stale = d.pop("stale")

        missing = d.pop("missing")

        refused = d.pop("refused")

        translation_source_batch_result_repo_translations = cls(
            recorded=recorded,
            unchanged=unchanged,
            stale=stale,
            missing=missing,
            refused=refused,
        )

        translation_source_batch_result_repo_translations.additional_properties = d
        return translation_source_batch_result_repo_translations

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
