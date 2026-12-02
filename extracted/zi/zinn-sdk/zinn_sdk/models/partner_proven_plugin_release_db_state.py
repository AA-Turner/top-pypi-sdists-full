from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="PartnerProvenPluginReleaseDbState")


@_attrs_define
class PartnerProvenPluginReleaseDbState:
    """What of a site's database the plugin owns, as SQL LIKE patterns: its options, its tables (relative to the site's
    table prefix) and its post-meta keys. Snapshot them before the update and restore them on a rollback (docs/899 §11).

        Attributes:
            options (list[str]):
            tables (list[str]):
            postmeta (list[str]):
    """

    options: list[str]
    tables: list[str]
    postmeta: list[str]

    def to_dict(self) -> dict[str, Any]:
        options = self.options

        tables = self.tables

        postmeta = self.postmeta

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "options": options,
                "tables": tables,
                "postmeta": postmeta,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        options = cast(list[str], d.pop("options"))

        tables = cast(list[str], d.pop("tables"))

        postmeta = cast(list[str], d.pop("postmeta"))

        partner_proven_plugin_release_db_state = cls(
            options=options,
            tables=tables,
            postmeta=postmeta,
        )

        return partner_proven_plugin_release_db_state
