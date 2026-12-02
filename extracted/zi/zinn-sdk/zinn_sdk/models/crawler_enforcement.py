from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.crawler_enforcement_reason import CrawlerEnforcementReason

T = TypeVar("T", bound="CrawlerEnforcement")


@_attrs_define
class CrawlerEnforcement:
    """Whether the stored crawler policy is actually a rule on a web server, and if not why not (#1954, D8300).

    ⛔ These are two different questions and collapsing them is the defect this schema exists to prevent. `supported` is
    a property of the site's PLATFORM and is answerable without contacting anything; `applied` is a claim only a
    successful WRITE can make, so it is `false` on a read unless a previous write recorded success on the policy row.
    Inferring "enforced" from "a policy row exists" is precisely how nine backlink crawlers were reported blocked while
    every one of them was served a `200`.

        Attributes:
            supported (bool): Whether this site's platform can carry server-level crawler rules.
            applied (bool): Whether the rules are currently written to the site's web server.
            reason (CrawlerEnforcementReason): Empty when supported and applied; otherwise why the stored policy is not a
                rule on a server. `pending` (D30500) is what a save answers on a supported platform: the policy is stored and a
                background workflow is writing it to the server now; re-read the policy until the reason changes to `""`
                (enforced) or to the failure the workflow recorded. A save never waits for the server.
    """

    supported: bool
    applied: bool
    reason: CrawlerEnforcementReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        supported = self.supported

        applied = self.applied

        reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "supported": supported,
                "applied": applied,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        supported = d.pop("supported")

        applied = d.pop("applied")

        reason = CrawlerEnforcementReason(d.pop("reason"))

        crawler_enforcement = cls(
            supported=supported,
            applied=applied,
            reason=reason,
        )

        crawler_enforcement.additional_properties = d
        return crawler_enforcement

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
