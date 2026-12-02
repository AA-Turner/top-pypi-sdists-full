from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.email_routing_action import EmailRoutingAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainEmailRoutingRuleWrite")


@_attrs_define
class DomainEmailRoutingRuleWrite:
    """
    Attributes:
        matcher (str):  Example: sales@example.com.
        destinations (list[str]):
        action (EmailRoutingAction | Unset): `drop` is a chosen behaviour — it is how a catch-all silently discards spam
            — and is never inferred from an empty destination list. Example: forward.
        name (str | Unset):
        enabled (bool | Unset):  Default: True.
    """

    matcher: str
    destinations: list[str]
    action: EmailRoutingAction | Unset = UNSET
    name: str | Unset = UNSET
    enabled: bool | Unset = True

    def to_dict(self) -> dict[str, Any]:
        matcher = self.matcher

        destinations = self.destinations

        action: str | Unset = UNSET
        if not isinstance(self.action, Unset):
            action = self.action.value

        name = self.name

        enabled = self.enabled

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "matcher": matcher,
                "destinations": destinations,
            }
        )
        if action is not UNSET:
            field_dict["action"] = action
        if name is not UNSET:
            field_dict["name"] = name
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        matcher = d.pop("matcher")

        destinations = cast(list[str], d.pop("destinations"))

        _action = d.pop("action", UNSET)
        action: EmailRoutingAction | Unset
        if isinstance(_action, Unset):
            action = UNSET
        else:
            action = EmailRoutingAction(_action)

        name = d.pop("name", UNSET)

        enabled = d.pop("enabled", UNSET)

        domain_email_routing_rule_write = cls(
            matcher=matcher,
            destinations=destinations,
            action=action,
            name=name,
            enabled=enabled,
        )

        return domain_email_routing_rule_write
