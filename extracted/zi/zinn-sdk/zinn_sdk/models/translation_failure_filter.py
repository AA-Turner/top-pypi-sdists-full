from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TranslationFailureFilter")


@_attrs_define
class TranslationFailureFilter:
    """Which failures to re-queue. Empty means all of them — deliberately allowed, and deliberately not the default any UI
    should offer first.

        Attributes:
            locale (str | Unset):
            surface (str | Unset):
            reason (str | Unset): Substring of the stored error, e.g. `byte-identical`.
    """

    locale: str | Unset = UNSET
    surface: str | Unset = UNSET
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        locale = self.locale

        surface = self.surface

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if locale is not UNSET:
            field_dict["locale"] = locale
        if surface is not UNSET:
            field_dict["surface"] = surface
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        locale = d.pop("locale", UNSET)

        surface = d.pop("surface", UNSET)

        reason = d.pop("reason", UNSET)

        translation_failure_filter = cls(
            locale=locale,
            surface=surface,
            reason=reason,
        )

        translation_failure_filter.additional_properties = d
        return translation_failure_filter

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
