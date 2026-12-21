from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_firewall_apply_state import SiteFirewallApplyState
from ..models.site_firewall_login import SiteFirewallLogin
from ..models.site_firewall_rule_sets_item import SiteFirewallRuleSetsItem
from ..models.site_firewall_xmlrpc import SiteFirewallXmlrpc

if TYPE_CHECKING:
    from ..models.site_firewall_flood import SiteFirewallFlood


T = TypeVar("T", bound="SiteFirewall")


@_attrs_define
class SiteFirewall:
    """
    Attributes:
        site_id (UUID):
        trusted_skips_challenge (bool): Whether an address on `trusted` is exempt from "check every visitor"
            (`challenge_until`). False on a site served by OpenLiteSpeed (a customer's own server on the standard stack):
            there the trusted list skips the rule sets but the visitor check still asks every address, so the panel says so
            (CP-G7).
        app_profile (str): The per-application hardening profile the site's rules come from: `wordpress`, an application
            key such as `drupal` or `nextcloud`, the generic PHP baseline, or empty for a site with no application rules
            (static, Node and the like).
        wordpress_controls (bool): True only for WordPress and WooCommerce. When false, `login`, `xmlrpc` and
            `admin_trusted_only` do not apply to the site, the panel hides them, and an update that sets them is refused.
        login (SiteFirewallLogin): Login attempts per visitor per 5 minutes — standard 10 (the platform floor), strict
            5.
        xmlrpc (SiteFirewallXmlrpc): `limited`: XML-RPC answers under the login limit; `blocked`: refused outright.
        rule_sets (list[SiteFirewallRuleSetsItem]):
        available_rule_sets (list[str]):
        trusted (list[str]): Addresses never challenged and exempt from the site's own rule sets.
        admin_trusted_only (bool): Only trusted addresses may reach the login page and wp-admin.
        challenge_until (datetime.datetime | None): The customer's own "check every visitor" mode runs until then; null
            is off.
        platform_rules (list[str]): Always-on platform rules (keys). Not editable.
        apply_state (SiteFirewallApplyState):
        applied_at (datetime.datetime | None):
        apply_error (str):
        flood (None | SiteFirewallFlood):
        recent_floods (list[SiteFirewallFlood]):
    """

    site_id: UUID
    trusted_skips_challenge: bool
    app_profile: str
    wordpress_controls: bool
    login: SiteFirewallLogin
    xmlrpc: SiteFirewallXmlrpc
    rule_sets: list[SiteFirewallRuleSetsItem]
    available_rule_sets: list[str]
    trusted: list[str]
    admin_trusted_only: bool
    challenge_until: datetime.datetime | None
    platform_rules: list[str]
    apply_state: SiteFirewallApplyState
    applied_at: datetime.datetime | None
    apply_error: str
    flood: None | SiteFirewallFlood
    recent_floods: list[SiteFirewallFlood]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_firewall_flood import SiteFirewallFlood  # noqa: PLC0415

        site_id = str(self.site_id)

        trusted_skips_challenge = self.trusted_skips_challenge

        app_profile = self.app_profile

        wordpress_controls = self.wordpress_controls

        login = self.login.value

        xmlrpc = self.xmlrpc.value

        rule_sets = []
        for rule_sets_item_data in self.rule_sets:
            rule_sets_item = rule_sets_item_data.value
            rule_sets.append(rule_sets_item)

        available_rule_sets = self.available_rule_sets

        trusted = self.trusted

        admin_trusted_only = self.admin_trusted_only

        challenge_until: None | str
        if isinstance(self.challenge_until, datetime.datetime):
            challenge_until = self.challenge_until.isoformat()
        else:
            challenge_until = self.challenge_until

        platform_rules = self.platform_rules

        apply_state = self.apply_state.value

        applied_at: None | str
        if isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        apply_error = self.apply_error

        flood: dict[str, Any] | None
        if isinstance(self.flood, SiteFirewallFlood):
            flood = self.flood.to_dict()
        else:
            flood = self.flood

        recent_floods = []
        for recent_floods_item_data in self.recent_floods:
            recent_floods_item = recent_floods_item_data.to_dict()
            recent_floods.append(recent_floods_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "trusted_skips_challenge": trusted_skips_challenge,
                "app_profile": app_profile,
                "wordpress_controls": wordpress_controls,
                "login": login,
                "xmlrpc": xmlrpc,
                "rule_sets": rule_sets,
                "available_rule_sets": available_rule_sets,
                "trusted": trusted,
                "admin_trusted_only": admin_trusted_only,
                "challenge_until": challenge_until,
                "platform_rules": platform_rules,
                "apply_state": apply_state,
                "applied_at": applied_at,
                "apply_error": apply_error,
                "flood": flood,
                "recent_floods": recent_floods,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_firewall_flood import SiteFirewallFlood  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        trusted_skips_challenge = d.pop("trusted_skips_challenge")

        app_profile = d.pop("app_profile")

        wordpress_controls = d.pop("wordpress_controls")

        login = SiteFirewallLogin(d.pop("login"))

        xmlrpc = SiteFirewallXmlrpc(d.pop("xmlrpc"))

        rule_sets = []
        _rule_sets = d.pop("rule_sets")
        for rule_sets_item_data in _rule_sets:
            rule_sets_item = SiteFirewallRuleSetsItem(rule_sets_item_data)

            rule_sets.append(rule_sets_item)

        available_rule_sets = cast(list[str], d.pop("available_rule_sets"))

        trusted = cast(list[str], d.pop("trusted"))

        admin_trusted_only = d.pop("admin_trusted_only")

        def _parse_challenge_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                challenge_until_type_0 = datetime.datetime.fromisoformat(data)

                return challenge_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        challenge_until = _parse_challenge_until(d.pop("challenge_until"))

        platform_rules = cast(list[str], d.pop("platform_rules"))

        apply_state = SiteFirewallApplyState(d.pop("apply_state"))

        def _parse_applied_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        applied_at = _parse_applied_at(d.pop("applied_at"))

        apply_error = d.pop("apply_error")

        def _parse_flood(data: object) -> None | SiteFirewallFlood:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                flood_type_0 = SiteFirewallFlood.from_dict(data)

                return flood_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteFirewallFlood, data)

        flood = _parse_flood(d.pop("flood"))

        recent_floods = []
        _recent_floods = d.pop("recent_floods")
        for recent_floods_item_data in _recent_floods:
            recent_floods_item = SiteFirewallFlood.from_dict(recent_floods_item_data)

            recent_floods.append(recent_floods_item)

        site_firewall = cls(
            site_id=site_id,
            trusted_skips_challenge=trusted_skips_challenge,
            app_profile=app_profile,
            wordpress_controls=wordpress_controls,
            login=login,
            xmlrpc=xmlrpc,
            rule_sets=rule_sets,
            available_rule_sets=available_rule_sets,
            trusted=trusted,
            admin_trusted_only=admin_trusted_only,
            challenge_until=challenge_until,
            platform_rules=platform_rules,
            apply_state=apply_state,
            applied_at=applied_at,
            apply_error=apply_error,
            flood=flood,
            recent_floods=recent_floods,
        )

        site_firewall.additional_properties = d
        return site_firewall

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
