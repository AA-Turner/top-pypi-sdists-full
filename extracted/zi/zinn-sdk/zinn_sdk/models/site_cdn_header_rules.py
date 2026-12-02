from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.cdn_header_rule import CdnHeaderRule


T = TypeVar("T", bound="SiteCdnHeaderRules")


@_attrs_define
class SiteCdnHeaderRules:
    """
    Attributes:
        site_id (UUID):
        supported (bool):
        rules (list[CdnHeaderRule]):
        max_rules (int): How many rules this site may have, its current ones included.
        protected_headers (list[str]): Header names no rule may set or remove (lower-case); `cf-*` too.
    """

    site_id: UUID
    supported: bool
    rules: list[CdnHeaderRule]
    max_rules: int
    protected_headers: list[str]

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        supported = self.supported

        rules = []
        for rules_item_data in self.rules:
            rules_item = rules_item_data.to_dict()
            rules.append(rules_item)

        max_rules = self.max_rules

        protected_headers = self.protected_headers

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "supported": supported,
                "rules": rules,
                "max_rules": max_rules,
                "protected_headers": protected_headers,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cdn_header_rule import CdnHeaderRule  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        supported = d.pop("supported")

        rules = []
        _rules = d.pop("rules")
        for rules_item_data in _rules:
            rules_item = CdnHeaderRule.from_dict(rules_item_data)

            rules.append(rules_item)

        max_rules = d.pop("max_rules")

        protected_headers = cast(list[str], d.pop("protected_headers"))

        site_cdn_header_rules = cls(
            site_id=site_id,
            supported=supported,
            rules=rules,
            max_rules=max_rules,
            protected_headers=protected_headers,
        )

        return site_cdn_header_rules
