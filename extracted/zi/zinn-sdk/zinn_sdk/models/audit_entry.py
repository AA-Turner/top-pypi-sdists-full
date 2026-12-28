from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.audit_entry_metadata import AuditEntryMetadata


T = TypeVar("T", bound="AuditEntry")


@_attrs_define
class AuditEntry:
    """One immutable, append-only audit record.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        actor (str): Who acted — `user:<id>`, `apikey:<id>` or `mcp:<id>`. An organisation's own reader sees every other
            writer (the platform's agent, a staff tool, an automatic job) as `agent:platform` or `system`, never a staff or
            tool name; staff read it whole (changed 2026-12-02). Example: user:0190f1a2-3b4c-7d8e-9f01-234567890abc.
        action (str): Machine-readable action code. Example: apikey.created.
        target (str): What was acted on (e.g. a key prefix); may be empty. A customer reads it empty on an action whose
            target names an internal secret path (`ads.grant_retire`); staff read it whole. Example: EXAMPLEPREFIX00.
        metadata (AuditEntryMetadata): Action-specific context. Never contains secrets. An organisation's own reader
            receives only the keys published for that row's `action`: an action with no published keys answers `{}`, and
            staff-entered free text (a reason, a note) is never included. `action`, `target`, `actor` and `ts` are always
            returned. (Changed 2026-10-11: this object used to be returned unfiltered, which exposed internal staff notes,
            see the API changelog.)
        ts (datetime.datetime): When the action was recorded.
        org_id (None | Unset | UUID): The organization the action was taken in; null if that org was since deleted.
        actor_name (None | str | Unset): The name of who acted when it is a member, an API key or an AI connection of
            this row's own organisation; null otherwise. Example: Sam Taylor.
        target_name (None | str | Unset): The target's human name when it is a site (its hostname) or a domain (its
            name) that belongs to this row's own organisation; null otherwise. A reader sees "Site example.com" instead of a
            short id (2026-11-28). Example: example.com.
    """

    id: UUID
    actor: str
    action: str
    target: str
    metadata: AuditEntryMetadata
    ts: datetime.datetime
    org_id: None | Unset | UUID = UNSET
    actor_name: None | str | Unset = UNSET
    target_name: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        actor = self.actor

        action = self.action

        target = self.target

        metadata = self.metadata.to_dict()

        ts = self.ts.isoformat()

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        actor_name: None | str | Unset
        if isinstance(self.actor_name, Unset):
            actor_name = UNSET
        else:
            actor_name = self.actor_name

        target_name: None | str | Unset
        if isinstance(self.target_name, Unset):
            target_name = UNSET
        else:
            target_name = self.target_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "actor": actor,
                "action": action,
                "target": target,
                "metadata": metadata,
                "ts": ts,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if actor_name is not UNSET:
            field_dict["actor_name"] = actor_name
        if target_name is not UNSET:
            field_dict["target_name"] = target_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.audit_entry_metadata import AuditEntryMetadata  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        actor = d.pop("actor")

        action = d.pop("action")

        target = d.pop("target")

        metadata = AuditEntryMetadata.from_dict(d.pop("metadata"))

        ts = datetime.datetime.fromisoformat(d.pop("ts"))

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        def _parse_actor_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        actor_name = _parse_actor_name(d.pop("actor_name", UNSET))

        def _parse_target_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        target_name = _parse_target_name(d.pop("target_name", UNSET))

        audit_entry = cls(
            id=id,
            actor=actor,
            action=action,
            target=target,
            metadata=metadata,
            ts=ts,
            org_id=org_id,
            actor_name=actor_name,
            target_name=target_name,
        )

        audit_entry.additional_properties = d
        return audit_entry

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
