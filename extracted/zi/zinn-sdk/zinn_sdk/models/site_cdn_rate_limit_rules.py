from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.site_cdn_rate_limit_limits import SiteCdnRateLimitLimits
    from ..models.site_cdn_rate_limit_rule import SiteCdnRateLimitRule


T = TypeVar("T", bound="SiteCdnRateLimitRules")


@_attrs_define
class SiteCdnRateLimitRules:
    """
    Attributes:
        site_id (UUID):
        supported (bool):
        rules (list[SiteCdnRateLimitRule]):
        limits (SiteCdnRateLimitLimits):
    """

    site_id: UUID
    supported: bool
    rules: list[SiteCdnRateLimitRule]
    limits: SiteCdnRateLimitLimits

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        supported = self.supported

        rules = []
        for rules_item_data in self.rules:
            rules_item = rules_item_data.to_dict()
            rules.append(rules_item)

        limits = self.limits.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "supported": supported,
                "rules": rules,
                "limits": limits,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cdn_rate_limit_limits import SiteCdnRateLimitLimits  # noqa: PLC0415
        from ..models.site_cdn_rate_limit_rule import SiteCdnRateLimitRule  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        supported = d.pop("supported")

        rules = []
        _rules = d.pop("rules")
        for rules_item_data in _rules:
            rules_item = SiteCdnRateLimitRule.from_dict(rules_item_data)

            rules.append(rules_item)

        limits = SiteCdnRateLimitLimits.from_dict(d.pop("limits"))

        site_cdn_rate_limit_rules = cls(
            site_id=site_id,
            supported=supported,
            rules=rules,
            limits=limits,
        )

        return site_cdn_rate_limit_rules
