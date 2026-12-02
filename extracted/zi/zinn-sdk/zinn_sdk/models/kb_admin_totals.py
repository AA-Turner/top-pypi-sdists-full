from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="KbAdminTotals")


@_attrs_define
class KbAdminTotals:
    """Headline counts for the WHOLE knowledge base, independent of the page and of the `status`/`q` filters (ADMINWALK
    r128: the console counted only its loaded page).

        Attributes:
            published (int):
            draft (int):
            english_only (int): Published articles that no locale serves up to date (coverage `served == 0`).
    """

    published: int
    draft: int
    english_only: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        published = self.published

        draft = self.draft

        english_only = self.english_only

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "published": published,
                "draft": draft,
                "english_only": english_only,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        published = d.pop("published")

        draft = d.pop("draft")

        english_only = d.pop("english_only")

        kb_admin_totals = cls(
            published=published,
            draft=draft,
            english_only=english_only,
        )

        kb_admin_totals.additional_properties = d
        return kb_admin_totals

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
