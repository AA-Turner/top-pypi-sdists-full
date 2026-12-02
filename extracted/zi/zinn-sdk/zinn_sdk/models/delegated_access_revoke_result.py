from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="DelegatedAccessRevokeResult")


@_attrs_define
class DelegatedAccessRevokeResult:
    """
    Attributes:
        revoked (int):
        membership_removed (bool):
        wp_admin_sites (int): Sites where this person had opened WordPress admin from the dashboard recently enough for
            a live session to still exist, and where one is therefore being ended. Ending it happens on the site itself and
            only ever touches sessions the platform opened — never the owner's own WordPress logins.
        wp_admin_sites_stale_plugin (int): How many of `wp_admin_sites` are running a Zinn® plugin older than the
            release that can end a live session. On those the person keeps WordPress admin until WordPress ends the session
            itself. Only sites whose plugin version was actually read are counted, so this is never a guess; the outcome for
            every site appears in that site's WordPress activity.
    """

    revoked: int
    membership_removed: bool
    wp_admin_sites: int
    wp_admin_sites_stale_plugin: int

    def to_dict(self) -> dict[str, Any]:
        revoked = self.revoked

        membership_removed = self.membership_removed

        wp_admin_sites = self.wp_admin_sites

        wp_admin_sites_stale_plugin = self.wp_admin_sites_stale_plugin

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "revoked": revoked,
                "membership_removed": membership_removed,
                "wp_admin_sites": wp_admin_sites,
                "wp_admin_sites_stale_plugin": wp_admin_sites_stale_plugin,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        revoked = d.pop("revoked")

        membership_removed = d.pop("membership_removed")

        wp_admin_sites = d.pop("wp_admin_sites")

        wp_admin_sites_stale_plugin = d.pop("wp_admin_sites_stale_plugin")

        delegated_access_revoke_result = cls(
            revoked=revoked,
            membership_removed=membership_removed,
            wp_admin_sites=wp_admin_sites,
            wp_admin_sites_stale_plugin=wp_admin_sites_stale_plugin,
        )

        return delegated_access_revoke_result
