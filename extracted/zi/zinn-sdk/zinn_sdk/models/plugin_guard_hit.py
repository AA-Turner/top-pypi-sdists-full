from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_guard_hit_kind import PluginGuardHitKind
from ..models.plugin_guard_hit_state import PluginGuardHitState
from ..models.plugin_guard_hit_verdict import PluginGuardHitVerdict
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.plugin_guard_hit_entries_item import PluginGuardHitEntriesItem


T = TypeVar("T", bound="PluginGuardHit")


@_attrs_define
class PluginGuardHit:
    """One plugin-guard finding or refusal. Staff reads add the staff-only fields.

    Attributes:
        id (UUID):
        kind (PluginGuardHitKind):
        verdict (PluginGuardHitVerdict):
        state (PluginGuardHitState):
        path (str): Path relative to the site's public folder, or the refused plugin or file name.
        plugin (str): A blocked plugin's folder name (empty for a phishing finding).
        door (str): For a refusal: install, upload, theme-upload or rollout.
        first_seen_at (datetime.datetime):
        last_seen_at (datetime.datetime):
        quarantined_at (datetime.datetime | None | Unset):
        review_requested_at (datetime.datetime | None | Unset):
        resolved_at (datetime.datetime | None | Unset):
        site_id (UUID | Unset): Staff only.
        org_id (UUID | Unset): Staff only.
        domain (str | Unset): Staff list only.
        worker (str | Unset): Staff only.
        entries (list[PluginGuardHitEntriesItem] | Unset): Staff only - the blocklist entries that matched.
        evidence (str | Unset): Staff only - marker names or the matching rule, never file bytes.
        version (str | Unset): Staff only.
        quarantined_to (str | Unset): Staff only.
        notified_at (datetime.datetime | None | Unset): Staff only.
        actor (str | Unset): Staff only.
    """

    id: UUID
    kind: PluginGuardHitKind
    verdict: PluginGuardHitVerdict
    state: PluginGuardHitState
    path: str
    plugin: str
    door: str
    first_seen_at: datetime.datetime
    last_seen_at: datetime.datetime
    quarantined_at: datetime.datetime | None | Unset = UNSET
    review_requested_at: datetime.datetime | None | Unset = UNSET
    resolved_at: datetime.datetime | None | Unset = UNSET
    site_id: UUID | Unset = UNSET
    org_id: UUID | Unset = UNSET
    domain: str | Unset = UNSET
    worker: str | Unset = UNSET
    entries: list[PluginGuardHitEntriesItem] | Unset = UNSET
    evidence: str | Unset = UNSET
    version: str | Unset = UNSET
    quarantined_to: str | Unset = UNSET
    notified_at: datetime.datetime | None | Unset = UNSET
    actor: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        verdict = self.verdict.value

        state = self.state.value

        path = self.path

        plugin = self.plugin

        door = self.door

        first_seen_at = self.first_seen_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        quarantined_at: None | str | Unset
        if isinstance(self.quarantined_at, Unset):
            quarantined_at = UNSET
        elif isinstance(self.quarantined_at, datetime.datetime):
            quarantined_at = self.quarantined_at.isoformat()
        else:
            quarantined_at = self.quarantined_at

        review_requested_at: None | str | Unset
        if isinstance(self.review_requested_at, Unset):
            review_requested_at = UNSET
        elif isinstance(self.review_requested_at, datetime.datetime):
            review_requested_at = self.review_requested_at.isoformat()
        else:
            review_requested_at = self.review_requested_at

        resolved_at: None | str | Unset
        if isinstance(self.resolved_at, Unset):
            resolved_at = UNSET
        elif isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        site_id: str | Unset = UNSET
        if not isinstance(self.site_id, Unset):
            site_id = str(self.site_id)

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        domain = self.domain

        worker = self.worker

        entries: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.entries, Unset):
            entries = []
            for entries_item_data in self.entries:
                entries_item = entries_item_data.to_dict()
                entries.append(entries_item)

        evidence = self.evidence

        version = self.version

        quarantined_to = self.quarantined_to

        notified_at: None | str | Unset
        if isinstance(self.notified_at, Unset):
            notified_at = UNSET
        elif isinstance(self.notified_at, datetime.datetime):
            notified_at = self.notified_at.isoformat()
        else:
            notified_at = self.notified_at

        actor = self.actor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "verdict": verdict,
                "state": state,
                "path": path,
                "plugin": plugin,
                "door": door,
                "first_seen_at": first_seen_at,
                "last_seen_at": last_seen_at,
            }
        )
        if quarantined_at is not UNSET:
            field_dict["quarantined_at"] = quarantined_at
        if review_requested_at is not UNSET:
            field_dict["review_requested_at"] = review_requested_at
        if resolved_at is not UNSET:
            field_dict["resolved_at"] = resolved_at
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if domain is not UNSET:
            field_dict["domain"] = domain
        if worker is not UNSET:
            field_dict["worker"] = worker
        if entries is not UNSET:
            field_dict["entries"] = entries
        if evidence is not UNSET:
            field_dict["evidence"] = evidence
        if version is not UNSET:
            field_dict["version"] = version
        if quarantined_to is not UNSET:
            field_dict["quarantined_to"] = quarantined_to
        if notified_at is not UNSET:
            field_dict["notified_at"] = notified_at
        if actor is not UNSET:
            field_dict["actor"] = actor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plugin_guard_hit_entries_item import PluginGuardHitEntriesItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = PluginGuardHitKind(d.pop("kind"))

        verdict = PluginGuardHitVerdict(d.pop("verdict"))

        state = PluginGuardHitState(d.pop("state"))

        path = d.pop("path")

        plugin = d.pop("plugin")

        door = d.pop("door")

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        def _parse_quarantined_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                quarantined_at_type_0 = datetime.datetime.fromisoformat(data)

                return quarantined_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        quarantined_at = _parse_quarantined_at(d.pop("quarantined_at", UNSET))

        def _parse_review_requested_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                review_requested_at_type_0 = datetime.datetime.fromisoformat(data)

                return review_requested_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        review_requested_at = _parse_review_requested_at(d.pop("review_requested_at", UNSET))

        def _parse_resolved_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        resolved_at = _parse_resolved_at(d.pop("resolved_at", UNSET))

        _site_id = d.pop("site_id", UNSET)
        site_id: UUID | Unset
        if isinstance(_site_id, Unset):
            site_id = UNSET
        else:
            site_id = UUID(_site_id)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        domain = d.pop("domain", UNSET)

        worker = d.pop("worker", UNSET)

        _entries = d.pop("entries", UNSET)
        entries: list[PluginGuardHitEntriesItem] | Unset = UNSET
        if _entries is not UNSET:
            entries = []
            for entries_item_data in _entries:
                entries_item = PluginGuardHitEntriesItem.from_dict(entries_item_data)

                entries.append(entries_item)

        evidence = d.pop("evidence", UNSET)

        version = d.pop("version", UNSET)

        quarantined_to = d.pop("quarantined_to", UNSET)

        def _parse_notified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                notified_at_type_0 = datetime.datetime.fromisoformat(data)

                return notified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        notified_at = _parse_notified_at(d.pop("notified_at", UNSET))

        actor = d.pop("actor", UNSET)

        plugin_guard_hit = cls(
            id=id,
            kind=kind,
            verdict=verdict,
            state=state,
            path=path,
            plugin=plugin,
            door=door,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
            quarantined_at=quarantined_at,
            review_requested_at=review_requested_at,
            resolved_at=resolved_at,
            site_id=site_id,
            org_id=org_id,
            domain=domain,
            worker=worker,
            entries=entries,
            evidence=evidence,
            version=version,
            quarantined_to=quarantined_to,
            notified_at=notified_at,
            actor=actor,
        )

        plugin_guard_hit.additional_properties = d
        return plugin_guard_hit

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
