from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MigrationReport")


@_attrs_define
class MigrationReport:
    """What the customer is told about a finished migration. Composed from the job's own counters, with a narrative added
    by the assistant when it is reachable. ⛔ A job whose assistant call failed gets this object with an empty
    `narrative` and `agent_unavailable` set — **never** no report, because "no report" is indistinguishable on a screen
    from "still running".

        Attributes:
            verification_code (str): The destination-vs-source verdict at the moment the report was written, or `""` for a
                clean pass. A machine code — `findings` is the part meant for a human.
            findings (list[str]): What happened, most important first, as machine codes the client localises. A closed
                vocabulary: the assistant is told it is closed and anything outside it is dropped rather than shown.
            next_steps (list[str]): What is the customer's to do, as machine codes. Separate list, separate question.
            narrative (str): Prose already in `locale` — generated *in* the language, so it is not localisable after the
                fact. `""` when the assistant was unavailable.
            locale (str):
            agent_unavailable (str): Why there is no narrative, as a machine code. ⭐ Present on purpose: a customer is
                entitled to know their report is the plain version rather than left wondering why it is short.
            created_at (datetime.datetime):
    """

    verification_code: str
    findings: list[str]
    next_steps: list[str]
    narrative: str
    locale: str
    agent_unavailable: str
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        verification_code = self.verification_code

        findings = self.findings

        next_steps = self.next_steps

        narrative = self.narrative

        locale = self.locale

        agent_unavailable = self.agent_unavailable

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "verification_code": verification_code,
                "findings": findings,
                "next_steps": next_steps,
                "narrative": narrative,
                "locale": locale,
                "agent_unavailable": agent_unavailable,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        verification_code = d.pop("verification_code")

        findings = cast(list[str], d.pop("findings"))

        next_steps = cast(list[str], d.pop("next_steps"))

        narrative = d.pop("narrative")

        locale = d.pop("locale")

        agent_unavailable = d.pop("agent_unavailable")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        migration_report = cls(
            verification_code=verification_code,
            findings=findings,
            next_steps=next_steps,
            narrative=narrative,
            locale=locale,
            agent_unavailable=agent_unavailable,
            created_at=created_at,
        )

        migration_report.additional_properties = d
        return migration_report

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
