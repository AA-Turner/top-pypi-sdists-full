from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteLinkReceipt")


@_attrs_define
class SiteLinkReceipt:
    """What one ingest batch did. It describes **this batch** and nothing about the org's data — the caller is a WordPress
    plugin, and anything richer would hand a description of a tenant's links to whoever guessed a hostname.

        Attributes:
            accepted (bool):
            ignored (bool): The batch belonged to a **superseded** pass and was dropped whole. Expected occasionally: the
                plugin's POST is fire-and-forget with a two-second timeout.
            posts (int):
            links (int):
            truncated (bool): A post reported more links than the per-post ceiling and the tail was dropped. Surfaced rather
                than swallowed — a report that silently under-counts is worse than one that says it could not see everything.
            reconciled (bool): This batch completed the pass, so the snapshot sweep ran.
            removed (int): Rows the sweep deleted. ⭐ The only externally visible proof the snapshot reconciliation works: a
                site whose links change while this stays `0` on every pass is the append-only rot this design exists to prevent.
            refused (None | str | Unset): Why a **completing** batch was not swept, when it was not — a lost batch, or one
                whose post list was truncated. ⛔ Reported rather than swallowed: a pass that keeps completing without
                reconciling is a report going quietly stale, and the site is the only place that can be fixed.
    """

    accepted: bool
    ignored: bool
    posts: int
    links: int
    truncated: bool
    reconciled: bool
    removed: int
    refused: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        accepted = self.accepted

        ignored = self.ignored

        posts = self.posts

        links = self.links

        truncated = self.truncated

        reconciled = self.reconciled

        removed = self.removed

        refused: None | str | Unset
        if isinstance(self.refused, Unset):
            refused = UNSET
        else:
            refused = self.refused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "accepted": accepted,
                "ignored": ignored,
                "posts": posts,
                "links": links,
                "truncated": truncated,
                "reconciled": reconciled,
                "removed": removed,
            }
        )
        if refused is not UNSET:
            field_dict["refused"] = refused

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        accepted = d.pop("accepted")

        ignored = d.pop("ignored")

        posts = d.pop("posts")

        links = d.pop("links")

        truncated = d.pop("truncated")

        reconciled = d.pop("reconciled")

        removed = d.pop("removed")

        def _parse_refused(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        refused = _parse_refused(d.pop("refused", UNSET))

        site_link_receipt = cls(
            accepted=accepted,
            ignored=ignored,
            posts=posts,
            links=links,
            truncated=truncated,
            reconciled=reconciled,
            removed=removed,
            refused=refused,
        )

        site_link_receipt.additional_properties = d
        return site_link_receipt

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
