from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.crawler_enforcement_reason import CrawlerEnforcementReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="CrawlerEnforcement")


@_attrs_define
class CrawlerEnforcement:
    """Whether the stored crawler policy is actually a rule on a web server, and if not why not.

    ⛔ These are two different questions and collapsing them is the defect this schema exists to prevent. `supported` is
    a property of the site's PLATFORM and is answerable without contacting anything; `applied` is a claim only a
    successful WRITE can make, so it is `false` on a read unless a previous write recorded success on the policy row.
    Inferring "enforced" from "a policy row exists" is precisely how nine backlink crawlers were reported blocked while
    every one of them was served a `200`.

        Attributes:
            supported (bool): Whether this site's platform can carry server-level crawler rules.
            applied (bool): Whether the rules are currently written to the site's web server.
            reason (CrawlerEnforcementReason): Empty when supported and applied; otherwise why the stored policy is not a
                rule on a server. `pending` is what a save answers on a supported platform: the policy is stored and a
                background workflow is writing it to the server now; re-read the policy until the reason changes to `""`
                (enforced) or to the failure the workflow recorded. A save never waits for the server.
            plugin_blocked (list[str] | Unset): P2c-083: the crawler keys the site's Zinn® Footprint WordPress plugin blocks
                ITSELF (its own crawler-block region of the `.htaccess`), read on the last apply that reached the server; empty
                when there is no such block or it has never been read. The plugin refuses these crawlers with a 403 whatever
                this policy says. It is the customer's choice in the plugin and is never overridden: a client names it and
                points to the plugin's settings.
    """

    supported: bool
    applied: bool
    reason: CrawlerEnforcementReason
    plugin_blocked: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        supported = self.supported

        applied = self.applied

        reason = self.reason.value

        plugin_blocked: list[str] | Unset = UNSET
        if not isinstance(self.plugin_blocked, Unset):
            plugin_blocked = self.plugin_blocked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "supported": supported,
                "applied": applied,
                "reason": reason,
            }
        )
        if plugin_blocked is not UNSET:
            field_dict["plugin_blocked"] = plugin_blocked

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        supported = d.pop("supported")

        applied = d.pop("applied")

        reason = CrawlerEnforcementReason(d.pop("reason"))

        plugin_blocked = cast(list[str], d.pop("plugin_blocked", UNSET))

        crawler_enforcement = cls(
            supported=supported,
            applied=applied,
            reason=reason,
            plugin_blocked=plugin_blocked,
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
