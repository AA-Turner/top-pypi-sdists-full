from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_ssh_access_unavailable_reason import SiteSshAccessUnavailableReason

if TYPE_CHECKING:
    from ..models.site_ssh_key import SiteSshKey


T = TypeVar("T", bound="SiteSshAccess")


@_attrs_define
class SiteSshAccess:
    """A site's SSH access: the authorised keys, whether the plan includes the service at all, and whether the package
    restricts SSH to a list of addresses.

        Attributes:
            permitted (bool): Whether SSH may be used on this site: the package type includes it AND the account is a paying
                one (trials and unpaid accounts are refused).
            own_server_id (str): The site's own cloud server when the site's org owns it, else `""`. Its firewall, which the
                customer sets, governs who can reach SSH, so a client links it rather than saying SSH is open to any address.
            unavailable_reason (SiteSshAccessUnavailableReason): Why `permitted` is false. `plan` = the package excludes
                SSH; `not_paying` = a trial or an account with no payment yet. Keys stay LISTED, adding one answers `422` with
                `refusal.ssh.paidOnly`, and the account's login shell is locked on the server (keys kept, SFTP unaffected) until
                the account pays, when it is restored automatically. Empty when permitted.
            can_create (bool): `permitted`, **and** the package has room for another key. Two fields rather than one because
                those are different sentences, and a single flag makes the screen say the wrong one.
            keys (list[SiteSshKey]): The keys currently authorised on the package.
            ip_allowlist (list[str]): The addresses SSH is restricted to, when it is restricted.
            ip_restricted (bool): Whether an address restriction is actually in force. ⛔ **Distinct from `ip_allowlist ==
                []` and never derived from it.** The vendor answers "no restriction" as null, and an empty list rendered as a
                restriction would tell the customer they are protected when the truth is the opposite.
            ip_allowlist_editable (bool): Whether the allow-list can be written. False today for a **vendor** reason rather
                than a plan one, so a client renders the list read-only instead of an editor that cannot save.
            host (str): What the customer puts after `@`. ⛔ Before this field existed the surface managed keys for a
                destination it never named: a customer could add a key, see it listed, and find no host, user or port anywhere
                in the product. `""` when the platform does not publish one — a vendor package, for instance — and a client then
                says so rather than rendering a plausible guess. Example: 138.199.214.127.
            port (int): The TCP port to connect to. 22 unless a host is wired otherwise. Example: 22.
            username (str): The account name to log in as — the site's own system account, not the customer's email or panel
                login. `""` when unknown. Example: zcfb737b7d942525dae726ef04a2c4.
    """

    permitted: bool
    own_server_id: str
    unavailable_reason: SiteSshAccessUnavailableReason
    can_create: bool
    keys: list[SiteSshKey]
    ip_allowlist: list[str]
    ip_restricted: bool
    ip_allowlist_editable: bool
    host: str
    port: int
    username: str

    def to_dict(self) -> dict[str, Any]:
        permitted = self.permitted

        own_server_id = self.own_server_id

        unavailable_reason = self.unavailable_reason.value

        can_create = self.can_create

        keys = []
        for keys_item_data in self.keys:
            keys_item = keys_item_data.to_dict()
            keys.append(keys_item)

        ip_allowlist = self.ip_allowlist

        ip_restricted = self.ip_restricted

        ip_allowlist_editable = self.ip_allowlist_editable

        host = self.host

        port = self.port

        username = self.username

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "permitted": permitted,
                "own_server_id": own_server_id,
                "unavailable_reason": unavailable_reason,
                "can_create": can_create,
                "keys": keys,
                "ip_allowlist": ip_allowlist,
                "ip_restricted": ip_restricted,
                "ip_allowlist_editable": ip_allowlist_editable,
                "host": host,
                "port": port,
                "username": username,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_ssh_key import SiteSshKey  # noqa: PLC0415

        d = dict(src_dict)
        permitted = d.pop("permitted")

        own_server_id = d.pop("own_server_id")

        unavailable_reason = SiteSshAccessUnavailableReason(d.pop("unavailable_reason"))

        can_create = d.pop("can_create")

        keys = []
        _keys = d.pop("keys")
        for keys_item_data in _keys:
            keys_item = SiteSshKey.from_dict(keys_item_data)

            keys.append(keys_item)

        ip_allowlist = cast(list[str], d.pop("ip_allowlist"))

        ip_restricted = d.pop("ip_restricted")

        ip_allowlist_editable = d.pop("ip_allowlist_editable")

        host = d.pop("host")

        port = d.pop("port")

        username = d.pop("username")

        site_ssh_access = cls(
            permitted=permitted,
            own_server_id=own_server_id,
            unavailable_reason=unavailable_reason,
            can_create=can_create,
            keys=keys,
            ip_allowlist=ip_allowlist,
            ip_restricted=ip_restricted,
            ip_allowlist_editable=ip_allowlist_editable,
            host=host,
            port=port,
            username=username,
        )

        return site_ssh_access
