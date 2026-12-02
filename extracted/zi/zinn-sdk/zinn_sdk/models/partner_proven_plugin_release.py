from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.partner_proven_plugin_release_base_plugin import PartnerProvenPluginReleaseBasePlugin
from ..models.partner_proven_plugin_release_edition import PartnerProvenPluginReleaseEdition
from ..models.partner_proven_plugin_release_plugin import PartnerProvenPluginReleasePlugin
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_proven_plugin_release_db_state import PartnerProvenPluginReleaseDbState


T = TypeVar("T", bound="PartnerProvenPluginRelease")


@_attrs_define
class PartnerProvenPluginRelease:
    """
    Attributes:
        plugin (PartnerProvenPluginReleasePlugin):
        version (str):  Example: 2.7.2.
        zip_url (str): HTTPS, on our API host. A free build downloads with no credentials (signed grant); a licensed
            build needs the same partner key. Example: https://api.zinndigital.com/v1/partner/plugin-packages/zinn-
            chat/2.7.2?exp=1760054400&sig=0a9dc78b5d3b0aefc3163e16f6d486feb772ba9888880ab80c13ff69702fa6e8.
        sha256 (str): Lowercase hex SHA-256 of exactly the bytes at `zip_url`.
        proven_at (datetime.datetime): When the first staff or test site on the canary ring kept this version.
        notes (str):
        edition (PartnerProvenPluginReleaseEdition | Unset): Present only on a licensed-build row (first-party partner
            only). The plugin folder is `<base_plugin>-premium`, never laid over a free install.
        base_plugin (PartnerProvenPluginReleaseBasePlugin | Unset): The free plugin this licensed build belongs to
            (licensed rows only).
        db_state (PartnerProvenPluginReleaseDbState | Unset): What of a site's database the plugin owns, as SQL LIKE
            patterns: its options, its tables (relative to the site's table prefix) and its post-meta keys. Snapshot them
            before the update and restore them on a rollback (docs/899 §11).
    """

    plugin: PartnerProvenPluginReleasePlugin
    version: str
    zip_url: str
    sha256: str
    proven_at: datetime.datetime
    notes: str
    edition: PartnerProvenPluginReleaseEdition | Unset = UNSET
    base_plugin: PartnerProvenPluginReleaseBasePlugin | Unset = UNSET
    db_state: PartnerProvenPluginReleaseDbState | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        plugin = self.plugin.value

        version = self.version

        zip_url = self.zip_url

        sha256 = self.sha256

        proven_at = self.proven_at.isoformat()

        notes = self.notes

        edition: str | Unset = UNSET
        if not isinstance(self.edition, Unset):
            edition = self.edition.value

        base_plugin: str | Unset = UNSET
        if not isinstance(self.base_plugin, Unset):
            base_plugin = self.base_plugin.value

        db_state: dict[str, Any] | Unset = UNSET
        if not isinstance(self.db_state, Unset):
            db_state = self.db_state.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plugin": plugin,
                "version": version,
                "zip_url": zip_url,
                "sha256": sha256,
                "proven_at": proven_at,
                "notes": notes,
            }
        )
        if edition is not UNSET:
            field_dict["edition"] = edition
        if base_plugin is not UNSET:
            field_dict["base_plugin"] = base_plugin
        if db_state is not UNSET:
            field_dict["db_state"] = db_state

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_proven_plugin_release_db_state import PartnerProvenPluginReleaseDbState  # noqa: PLC0415

        d = dict(src_dict)
        plugin = PartnerProvenPluginReleasePlugin(d.pop("plugin"))

        version = d.pop("version")

        zip_url = d.pop("zip_url")

        sha256 = d.pop("sha256")

        proven_at = datetime.datetime.fromisoformat(d.pop("proven_at"))

        notes = d.pop("notes")

        _edition = d.pop("edition", UNSET)
        edition: PartnerProvenPluginReleaseEdition | Unset
        if isinstance(_edition, Unset):
            edition = UNSET
        else:
            edition = PartnerProvenPluginReleaseEdition(_edition)

        _base_plugin = d.pop("base_plugin", UNSET)
        base_plugin: PartnerProvenPluginReleaseBasePlugin | Unset
        if isinstance(_base_plugin, Unset):
            base_plugin = UNSET
        else:
            base_plugin = PartnerProvenPluginReleaseBasePlugin(_base_plugin)

        _db_state = d.pop("db_state", UNSET)
        db_state: PartnerProvenPluginReleaseDbState | Unset
        if isinstance(_db_state, Unset):
            db_state = UNSET
        else:
            db_state = PartnerProvenPluginReleaseDbState.from_dict(_db_state)

        partner_proven_plugin_release = cls(
            plugin=plugin,
            version=version,
            zip_url=zip_url,
            sha256=sha256,
            proven_at=proven_at,
            notes=notes,
            edition=edition,
            base_plugin=base_plugin,
            db_state=db_state,
        )

        return partner_proven_plugin_release
