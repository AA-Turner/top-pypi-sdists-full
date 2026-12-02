from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteCdnBudgetUpdate")


@_attrs_define
class SiteCdnBudgetUpdate:
    """
    Attributes:
        cap_minor (int): 0 for no per-site ceiling, otherwise at least the platform minimum.
    """

    cap_minor: int

    def to_dict(self) -> dict[str, Any]:
        cap_minor = self.cap_minor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "cap_minor": cap_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cap_minor = d.pop("cap_minor")

        site_cdn_budget_update = cls(
            cap_minor=cap_minor,
        )

        return site_cdn_budget_update
