"""Keeps the links of a long recording true while its segments go up one request at a time."""

from __future__ import annotations

from dataclasses import replace

from ovok_sdk.outbox.models import BundleEntry, OutboxItem, Resource
from ovok_sdk.outbox.store import OutboxStore
from ovok_sdk.resources.measurement_sender import created_observation_reference, rewrite_references

PLACEHOLDER_PREFIX = "urn:uuid:"


class GroupLinks:
    """Each segment can only point at what the server already saved.

    The group item learns each saved segment's reference as it lands, and the items sent later
    read it from there.

    Args:
        store: Where the recording's items are kept.
    """

    def __init__(self, store: OutboxStore) -> None:
        self._store = store

    def entries_to_send(self, item: OutboxItem) -> list[BundleEntry]:
        """Return the entries to send for an item of a recording, without links to unsaved Observations.

        Args:
            item: An item of a recording.

        Returns:
            The entries.
        """
        group = self._group_item_of(item)
        entries = item.entries if group is None else _with_saved_main(item, group)
        return _without_dangling_members(entries)

    def landed(self, item: OutboxItem, response: Resource) -> None:
        """Tell the recording's group item where a segment was saved.

        Args:
            item: The item the server accepted.
            response: The server's response.
        """
        group = self._group_item_of(item)
        placeholder = item.entries[0].get("fullUrl") if item.entries else None
        saved = created_observation_reference(response, 0)
        if group is not None and placeholder and saved:
            entries = rewrite_references(group.entries, {placeholder: saved})
            self._store.put(replace(group, entries=entries))

    def _group_item_of(self, segment: OutboxItem) -> OutboxItem | None:
        if segment.kind != "segment":
            return None
        group = next(
            (
                summary
                for summary in self._store.summaries(segment.owner_key)
                if summary.group == segment.group and summary.kind != "segment"
            ),
            None,
        )
        return None if group is None else self._store.get(group.id)


def _with_saved_main(segment: OutboxItem, group: OutboxItem) -> list[BundleEntry]:
    placeholder = _first_member(segment.entries[0])
    saved = _first_member(group.entries[-1]) if group.entries else None
    if placeholder is None or saved is None:
        return segment.entries
    is_main_saved = _is_placeholder(placeholder) and not _is_placeholder(saved)
    return rewrite_references(segment.entries, {placeholder: saved}) if is_main_saved else segment.entries


def _without_dangling_members(entries: list[BundleEntry]) -> list[BundleEntry]:
    in_request = {entry.get("fullUrl") for entry in entries if entry.get("fullUrl")}
    return [_resolvable_entry(entry, in_request) for entry in entries]


def _resolvable_entry(entry: BundleEntry, in_request: set[str]) -> BundleEntry:
    resource = entry.get("resource")
    members = resource.get("hasMember") if isinstance(resource, dict) else None
    if not isinstance(resource, dict) or not isinstance(members, list):
        return entry
    resolvable = [
        member
        for member in members
        if not _is_placeholder(member.get("reference")) or member.get("reference") in in_request
    ]
    if len(resolvable) == len(members):
        return entry
    kept = {key: value for key, value in resource.items() if key != "hasMember"}
    if resolvable:
        kept["hasMember"] = resolvable
    return {**entry, "resource": kept}


def _first_member(entry: BundleEntry) -> str | None:
    members = (entry.get("resource") or {}).get("hasMember") or [{}]
    return members[0].get("reference")


def _is_placeholder(reference: str | None) -> bool:
    return isinstance(reference, str) and reference.startswith(PLACEHOLDER_PREFIX)
