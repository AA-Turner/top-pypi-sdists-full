from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.cdn_cache_rule import CdnCacheRule


T = TypeVar("T", bound="SiteCdnCacheRules")


@_attrs_define
class SiteCdnCacheRules:
    """
    Attributes:
        site_id (UUID):
        supported (bool):
        rules (list[CdnCacheRule]):
        max_rules (int): How many rules this site may have, its current ones included.
        ttl_choices (list[int]): The lifetimes, in seconds, a rule may choose.
    """

    site_id: UUID
    supported: bool
    rules: list[CdnCacheRule]
    max_rules: int
    ttl_choices: list[int]

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        supported = self.supported

        rules = []
        for rules_item_data in self.rules:
            rules_item = rules_item_data.to_dict()
            rules.append(rules_item)

        max_rules = self.max_rules

        ttl_choices = self.ttl_choices

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "supported": supported,
                "rules": rules,
                "max_rules": max_rules,
                "ttl_choices": ttl_choices,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_cache_rule import CdnCacheRule  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        supported = d.pop("supported")

        rules = []
        _rules = d.pop("rules")
        for rules_item_data in _rules:
            rules_item = CdnCacheRule.from_dict(rules_item_data)

            rules.append(rules_item)

        max_rules = d.pop("max_rules")

        ttl_choices = cast(list[int], d.pop("ttl_choices"))

        site_cdn_cache_rules = cls(
            site_id=site_id,
            supported=supported,
            rules=rules,
            max_rules=max_rules,
            ttl_choices=ttl_choices,
        )

        return site_cdn_cache_rules
