from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="RecordRepoTranslationsResponse200")


@_attrs_define
class RecordRepoTranslationsResponse200:
    """
    Attributes:
        recorded (int):
        unchanged (int):
        stale (int):
        missing (int):
        refused (int): Items whose text breaks a term rendering pinned for its locale; the engine's row is kept
            unchanged.
        refused_items (list[str] | Unset): The refused items, each `field|locale`. The export writes the engine's copy
            for these instead of keeping the refused committed text (which re-paged alert i18n-export-drift-kept every run,
            01a1cbc3).
    """

    recorded: int
    unchanged: int
    stale: int
    missing: int
    refused: int
    refused_items: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        recorded = self.recorded

        unchanged = self.unchanged

        stale = self.stale

        missing = self.missing

        refused = self.refused

        refused_items: list[str] | Unset = UNSET
        if not isinstance(self.refused_items, Unset):
            refused_items = self.refused_items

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
        if refused_items is not UNSET:
            field_dict["refused_items"] = refused_items

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        recorded = d.pop("recorded")

        unchanged = d.pop("unchanged")

        stale = d.pop("stale")

        missing = d.pop("missing")

        refused = d.pop("refused")

        refused_items = cast(list[str], d.pop("refused_items", UNSET))

        record_repo_translations_response_200 = cls(
            recorded=recorded,
            unchanged=unchanged,
            stale=stale,
            missing=missing,
            refused=refused,
            refused_items=refused_items,
        )

        record_repo_translations_response_200.additional_properties = d
        return record_repo_translations_response_200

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
