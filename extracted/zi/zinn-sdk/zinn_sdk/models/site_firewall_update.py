from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_firewall_update_login import SiteFirewallUpdateLogin
from ..models.site_firewall_update_rule_sets_item import SiteFirewallUpdateRuleSetsItem
from ..models.site_firewall_update_xmlrpc import SiteFirewallUpdateXmlrpc
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteFirewallUpdate")


@_attrs_define
class SiteFirewallUpdate:
    """
    Attributes:
        login (SiteFirewallUpdateLogin | Unset):
        xmlrpc (SiteFirewallUpdateXmlrpc | Unset):
        rule_sets (list[SiteFirewallUpdateRuleSetsItem] | Unset):
        trusted (list[str] | Unset): IPv4 addresses, IPv4 ranges ending /8, /16 or /24, or single IPv6 addresses.
        admin_trusted_only (bool | Unset):
        challenge_hours (int | Unset):
    """

    login: SiteFirewallUpdateLogin | Unset = UNSET
    xmlrpc: SiteFirewallUpdateXmlrpc | Unset = UNSET
    rule_sets: list[SiteFirewallUpdateRuleSetsItem] | Unset = UNSET
    trusted: list[str] | Unset = UNSET
    admin_trusted_only: bool | Unset = UNSET
    challenge_hours: int | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        login: str | Unset = UNSET
        if not isinstance(self.login, Unset):
            login = self.login.value

        xmlrpc: str | Unset = UNSET
        if not isinstance(self.xmlrpc, Unset):
            xmlrpc = self.xmlrpc.value

        rule_sets: list[str] | Unset = UNSET
        if not isinstance(self.rule_sets, Unset):
            rule_sets = []
            for rule_sets_item_data in self.rule_sets:
                rule_sets_item = rule_sets_item_data.value
                rule_sets.append(rule_sets_item)

        trusted: list[str] | Unset = UNSET
        if not isinstance(self.trusted, Unset):
            trusted = self.trusted

        admin_trusted_only = self.admin_trusted_only

        challenge_hours = self.challenge_hours

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if login is not UNSET:
            field_dict["login"] = login
        if xmlrpc is not UNSET:
            field_dict["xmlrpc"] = xmlrpc
        if rule_sets is not UNSET:
            field_dict["rule_sets"] = rule_sets
        if trusted is not UNSET:
            field_dict["trusted"] = trusted
        if admin_trusted_only is not UNSET:
            field_dict["admin_trusted_only"] = admin_trusted_only
        if challenge_hours is not UNSET:
            field_dict["challenge_hours"] = challenge_hours

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _login = d.pop("login", UNSET)
        login: SiteFirewallUpdateLogin | Unset
        if isinstance(_login, Unset):
            login = UNSET
        else:
            login = SiteFirewallUpdateLogin(_login)

        _xmlrpc = d.pop("xmlrpc", UNSET)
        xmlrpc: SiteFirewallUpdateXmlrpc | Unset
        if isinstance(_xmlrpc, Unset):
            xmlrpc = UNSET
        else:
            xmlrpc = SiteFirewallUpdateXmlrpc(_xmlrpc)

        _rule_sets = d.pop("rule_sets", UNSET)
        rule_sets: list[SiteFirewallUpdateRuleSetsItem] | Unset = UNSET
        if _rule_sets is not UNSET:
            rule_sets = []
            for rule_sets_item_data in _rule_sets:
                rule_sets_item = SiteFirewallUpdateRuleSetsItem(rule_sets_item_data)

                rule_sets.append(rule_sets_item)

        trusted = cast(list[str], d.pop("trusted", UNSET))

        admin_trusted_only = d.pop("admin_trusted_only", UNSET)

        challenge_hours = d.pop("challenge_hours", UNSET)

        site_firewall_update = cls(
            login=login,
            xmlrpc=xmlrpc,
            rule_sets=rule_sets,
            trusted=trusted,
            admin_trusted_only=admin_trusted_only,
            challenge_hours=challenge_hours,
        )

        return site_firewall_update
