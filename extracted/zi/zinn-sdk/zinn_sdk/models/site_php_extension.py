from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SitePhpExtension")


@_attrs_define
class SitePhpExtension:
    """
    Attributes:
        name (str):
        tier (int): `0` a site is broken or insecure without · `1` market expectation, always on · `2` optional, the
            customer's per-site choice. Tier 3 is never offered.
        enabled (bool): Whether the extension is loaded. Once the site has been applied this is what the **box**
            reported; before that it is what the catalogue intends — see `confirmed`.
        confirmed (bool): `true` when `enabled` is a measurement read back from the machine, `false` when the site has
            never been applied and the row is still the catalogue's intention. Tier 0/1 rows used to be hard-coded `enabled:
            true` regardless of the box, which reported 13 absent extensions as present on a live site (D14360).
        locked (bool): Tier 0/1 (always on, not a choice), or a Tier 2 extension PHP itself has removed on this version.
        why (str): One sentence on what it is for.
        expiry_note (str): Set when PHP is removing the extension — `imap` is unbundled from 8.4. A toggle that says why
            it is going beats one that silently disappears at the next bump.
    """

    name: str
    tier: int
    enabled: bool
    confirmed: bool
    locked: bool
    why: str
    expiry_note: str

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        tier = self.tier

        enabled = self.enabled

        confirmed = self.confirmed

        locked = self.locked

        why = self.why

        expiry_note = self.expiry_note

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "tier": tier,
                "enabled": enabled,
                "confirmed": confirmed,
                "locked": locked,
                "why": why,
                "expiry_note": expiry_note,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        tier = d.pop("tier")

        enabled = d.pop("enabled")

        confirmed = d.pop("confirmed")

        locked = d.pop("locked")

        why = d.pop("why")

        expiry_note = d.pop("expiry_note")

        site_php_extension = cls(
            name=name,
            tier=tier,
            enabled=enabled,
            confirmed=confirmed,
            locked=locked,
            why=why,
            expiry_note=expiry_note,
        )

        return site_php_extension
