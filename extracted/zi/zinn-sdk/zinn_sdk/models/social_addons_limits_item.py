from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_addons_limits_item_key import SocialAddonsLimitsItemKey

T = TypeVar("T", bound="SocialAddonsLimitsItem")


@_attrs_define
class SocialAddonsLimitsItem:
    """
    Attributes:
        key (SocialAddonsLimitsItemKey):
        base (int):
        added (int):
        total (int): -1 is unlimited. For social_workspaces it is the CLIENT workspaces the plan sells (0 on plans below
            Agency), the same unit as used.
        used (int | None):
    """

    key: SocialAddonsLimitsItemKey
    base: int
    added: int
    total: int
    used: int | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        base = self.base

        added = self.added

        total = self.total

        used: int | None
        used = self.used

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "base": base,
                "added": added,
                "total": total,
                "used": used,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = SocialAddonsLimitsItemKey(d.pop("key"))

        base = d.pop("base")

        added = d.pop("added")

        total = d.pop("total")

        def _parse_used(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        used = _parse_used(d.pop("used"))

        social_addons_limits_item = cls(
            key=key,
            base=base,
            added=added,
            total=total,
            used=used,
        )

        social_addons_limits_item.additional_properties = d
        return social_addons_limits_item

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
