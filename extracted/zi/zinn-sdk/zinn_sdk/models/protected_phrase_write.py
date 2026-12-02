from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.protected_phrase_decision import ProtectedPhraseDecision
from ..types import UNSET, Unset

T = TypeVar("T", bound="ProtectedPhraseWrite")


@_attrs_define
class ProtectedPhraseWrite:
    """Create or update body. On `POST`, `phrase` and `rationale` are required. On `PATCH` every field is optional and only
    the ones sent are changed.

        Attributes:
            phrase (str):
            rationale (str):
            decision (ProtectedPhraseDecision | Unset): What was decided about a product NAME. `verbatim` — the whole phrase
                is a mark and must survive translation character for character. `mark_plus_prose` — it is a mark plus ordinary
                language, only the mark survives and the rest **must** be translated. `prose` — nothing in it is a mark; all of
                it translates.

                `prose` deliberately enforces nothing, and exists because a `mark_plus_prose` rule with an empty mark would look
                like it enforced something while enforcing nothing — the reassuring direction.
            mark (str | Unset):
            enabled (bool | Unset):
    """

    phrase: str
    rationale: str
    decision: ProtectedPhraseDecision | Unset = UNSET
    mark: str | Unset = UNSET
    enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phrase = self.phrase

        rationale = self.rationale

        decision: str | Unset = UNSET
        if not isinstance(self.decision, Unset):
            decision = self.decision.value

        mark = self.mark

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phrase": phrase,
                "rationale": rationale,
            }
        )
        if decision is not UNSET:
            field_dict["decision"] = decision
        if mark is not UNSET:
            field_dict["mark"] = mark
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        phrase = d.pop("phrase")

        rationale = d.pop("rationale")

        _decision = d.pop("decision", UNSET)
        decision: ProtectedPhraseDecision | Unset
        if isinstance(_decision, Unset):
            decision = UNSET
        else:
            decision = ProtectedPhraseDecision(_decision)

        mark = d.pop("mark", UNSET)

        enabled = d.pop("enabled", UNSET)

        protected_phrase_write = cls(
            phrase=phrase,
            rationale=rationale,
            decision=decision,
            mark=mark,
            enabled=enabled,
        )

        protected_phrase_write.additional_properties = d
        return protected_phrase_write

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
