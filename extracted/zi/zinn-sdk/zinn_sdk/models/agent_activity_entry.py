from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agent_activity_entry_args import AgentActivityEntryArgs
    from ..models.agent_sentence import AgentSentence


T = TypeVar("T", bound="AgentActivityEntry")


@_attrs_define
class AgentActivityEntry:
    """One action the platform agent took, or was refused. Refusals are recorded as deliberately as successes — a stream of
    `.denied` rows is exactly the reconnaissance an audit trail exists to surface.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            ts (datetime.datetime):
            actor (str): Always `agent:<connectionId>` — the agent's own actor namespace.
            action (str): `agent.tool.<name>` on success; `.denied`, `.write_disabled`, `.confirm_required`,
                `.spend_blocked` or `.error` on a refusal.
            target (str):
            tool (str): The tool name, lifted out of the metadata blob.
            result (str): The tool's summary, or the refusal reason.
            args (AgentActivityEntryArgs): The call arguments as stored — secret-like keys redacted and long values
                truncated at write time, never at read time.
            org_id (None | str): The org acted on, if any.
            ip (None | str):
            target_label (str | Unset): `target` with every site id we hold replaced by its hostname (`cache_purge:<uuid>` →
                `cache_purge:demo.example`). Blank when nothing in the target is a site — render `target` then (W39-U,
                2026-09-05).
            result_part (AgentSentence | None | Unset): `result` as a coded sentence when an agent proposal wrote it, so a
                console renders it in the reader's language; null for anything else.
    """

    id: UUID
    ts: datetime.datetime
    actor: str
    action: str
    target: str
    tool: str
    result: str
    args: AgentActivityEntryArgs
    org_id: None | str
    ip: None | str
    target_label: str | Unset = UNSET
    result_part: AgentSentence | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.agent_sentence import AgentSentence  # noqa: PLC0415

        id = str(self.id)

        ts = self.ts.isoformat()

        actor = self.actor

        action = self.action

        target = self.target

        tool = self.tool

        result = self.result

        args = self.args.to_dict()

        org_id: None | str
        org_id = self.org_id

        ip: None | str
        ip = self.ip

        target_label = self.target_label

        result_part: dict[str, Any] | None | Unset
        if isinstance(self.result_part, Unset):
            result_part = UNSET
        elif isinstance(self.result_part, AgentSentence):
            result_part = self.result_part.to_dict()
        else:
            result_part = self.result_part

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "ts": ts,
                "actor": actor,
                "action": action,
                "target": target,
                "tool": tool,
                "result": result,
                "args": args,
                "org_id": org_id,
                "ip": ip,
            }
        )
        if target_label is not UNSET:
            field_dict["target_label"] = target_label
        if result_part is not UNSET:
            field_dict["result_part"] = result_part

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_activity_entry_args import AgentActivityEntryArgs  # noqa: PLC0415
        from ..models.agent_sentence import AgentSentence  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        ts = datetime.datetime.fromisoformat(d.pop("ts"))

        actor = d.pop("actor")

        action = d.pop("action")

        target = d.pop("target")

        tool = d.pop("tool")

        result = d.pop("result")

        args = AgentActivityEntryArgs.from_dict(d.pop("args"))

        def _parse_org_id(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        org_id = _parse_org_id(d.pop("org_id"))

        def _parse_ip(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        ip = _parse_ip(d.pop("ip"))

        target_label = d.pop("target_label", UNSET)

        def _parse_result_part(data: object) -> AgentSentence | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                result_part_type_0 = AgentSentence.from_dict(data)

                return result_part_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgentSentence | None | Unset, data)

        result_part = _parse_result_part(d.pop("result_part", UNSET))

        agent_activity_entry = cls(
            id=id,
            ts=ts,
            actor=actor,
            action=action,
            target=target,
            tool=tool,
            result=result,
            args=args,
            org_id=org_id,
            ip=ip,
            target_label=target_label,
            result_part=result_part,
        )

        agent_activity_entry.additional_properties = d
        return agent_activity_entry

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
