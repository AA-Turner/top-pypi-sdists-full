from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.protected_phrase_decision import ProtectedPhraseDecision

T = TypeVar("T", bound="ProtectedPhrase")


@_attrs_define
class ProtectedPhrase:
    """One recorded decision about a product name.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        phrase (str):
        decision (ProtectedPhraseDecision): What was decided about a product NAME. `verbatim` — the whole phrase is a
            mark and must survive translation character for character. `mark_plus_prose` — it is a mark plus ordinary
            language, only the mark survives and the rest **must** be translated. `prose` — nothing in it is a mark; all of
            it translates.

            `prose` deliberately enforces nothing, and exists because a `mark_plus_prose` rule with an empty mark would look
            like it enforced something while enforcing nothing — the reassuring direction.
        mark (str): For `mark_plus_prose`, the part that must survive. Empty otherwise. It must itself be a `brand`
            glossary term, or nothing names it in the prompt and the validator would refuse every attempt with no way for a
            retry to do better.
        rationale (str): Why this decision was taken. Required, and it is the point of the record — a decision without
            its reasoning is indistinguishable from an oversight, which is the state this replaces.
        enabled (bool):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    phrase: str
    decision: ProtectedPhraseDecision
    mark: str
    rationale: str
    enabled: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        phrase = self.phrase

        decision = self.decision.value

        mark = self.mark

        rationale = self.rationale

        enabled = self.enabled

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "phrase": phrase,
                "decision": decision,
                "mark": mark,
                "rationale": rationale,
                "enabled": enabled,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        phrase = d.pop("phrase")

        decision = ProtectedPhraseDecision(d.pop("decision"))

        mark = d.pop("mark")

        rationale = d.pop("rationale")

        enabled = d.pop("enabled")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        protected_phrase = cls(
            id=id,
            phrase=phrase,
            decision=decision,
            mark=mark,
            rationale=rationale,
            enabled=enabled,
            created_at=created_at,
            updated_at=updated_at,
        )

        protected_phrase.additional_properties = d
        return protected_phrase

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
