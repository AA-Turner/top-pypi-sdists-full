from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_routing_action import EmailRoutingAction

T = TypeVar("T", bound="DomainEmailRoutingRule")


@_attrs_define
class DomainEmailRoutingRule:
    """
    Attributes:
        rule_id (str):  Example: 19ba9b05a8494aa5bc1d0f7fed03077f.
        matcher (str): The address this rule applies to. Empty for the catch-all. Example: sales@example.com.
        destinations (list[str]):
        action (EmailRoutingAction): `drop` is a chosen behaviour — it is how a catch-all silently discards spam — and
            is never inferred from an empty destination list. Example: forward.
        name (str):  Example: Sales.
        enabled (bool):  Example: True.
        catch_all (bool):  Example: False.
        unsupported (bool): `true` when the provider's rule uses a shape this API cannot express — a Worker target, say.
            Such a rule is shown read-only rather than hidden: hiding it would make this screen disagree with the customer's
            own provider dashboard, and rewriting it would destroy something we do not understand. Example: False.
    """

    rule_id: str
    matcher: str
    destinations: list[str]
    action: EmailRoutingAction
    name: str
    enabled: bool
    catch_all: bool
    unsupported: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rule_id = self.rule_id

        matcher = self.matcher

        destinations = self.destinations

        action = self.action.value

        name = self.name

        enabled = self.enabled

        catch_all = self.catch_all

        unsupported = self.unsupported

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rule_id": rule_id,
                "matcher": matcher,
                "destinations": destinations,
                "action": action,
                "name": name,
                "enabled": enabled,
                "catch_all": catch_all,
                "unsupported": unsupported,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rule_id = d.pop("rule_id")

        matcher = d.pop("matcher")

        destinations = cast(list[str], d.pop("destinations"))

        action = EmailRoutingAction(d.pop("action"))

        name = d.pop("name")

        enabled = d.pop("enabled")

        catch_all = d.pop("catch_all")

        unsupported = d.pop("unsupported")

        domain_email_routing_rule = cls(
            rule_id=rule_id,
            matcher=matcher,
            destinations=destinations,
            action=action,
            name=name,
            enabled=enabled,
            catch_all=catch_all,
            unsupported=unsupported,
        )

        domain_email_routing_rule.additional_properties = d
        return domain_email_routing_rule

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
