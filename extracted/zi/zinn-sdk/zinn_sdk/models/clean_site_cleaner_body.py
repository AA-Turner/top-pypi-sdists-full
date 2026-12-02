from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="CleanSiteCleanerBody")


@_attrs_define
class CleanSiteCleanerBody:
    """
    Attributes:
        select (list[str] | Unset): Item ids to clean; omit for every default-ticked item.
    """

    select: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        select: list[str] | Unset = UNSET
        if not isinstance(self.select, Unset):
            select = self.select

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if select is not UNSET:
            field_dict["select"] = select

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        select = cast(list[str], d.pop("select", UNSET))

        clean_site_cleaner_body = cls(
            select=select,
        )

        return clean_site_cleaner_body
