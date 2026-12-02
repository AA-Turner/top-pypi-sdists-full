from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ai_site_agent_check import AiSiteAgentCheck


T = TypeVar("T", bound="AiSiteAgentInstruction")


@_attrs_define
class AiSiteAgentInstruction:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        instruction (str):
        assessment (str): The AI's reading of the evidence against the claim. Empty when the model could not be reached
            — `notes` says so, and the evidence is still returned.
        incomplete (bool):
        confirmed_nothing (bool): True only when the AI genuinely looked and found nothing. False when the server could
            not be reached, so it can never be read as a clean bill of health for a site we failed to examine.
        notes (list[str] | Unset):
        check (AiSiteAgentCheck | None | Unset):
    """

    site_id: UUID
    instruction: str
    assessment: str
    incomplete: bool
    confirmed_nothing: bool
    notes: list[str] | Unset = UNSET
    check: AiSiteAgentCheck | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ai_site_agent_check import AiSiteAgentCheck  # noqa: PLC0415

        site_id = str(self.site_id)

        instruction = self.instruction

        assessment = self.assessment

        incomplete = self.incomplete

        confirmed_nothing = self.confirmed_nothing

        notes: list[str] | Unset = UNSET
        if not isinstance(self.notes, Unset):
            notes = self.notes

        check: dict[str, Any] | None | Unset
        if isinstance(self.check, Unset):
            check = UNSET
        elif isinstance(self.check, AiSiteAgentCheck):
            check = self.check.to_dict()
        else:
            check = self.check

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "instruction": instruction,
                "assessment": assessment,
                "incomplete": incomplete,
                "confirmed_nothing": confirmed_nothing,
            }
        )
        if notes is not UNSET:
            field_dict["notes"] = notes
        if check is not UNSET:
            field_dict["check"] = check

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_site_agent_check import AiSiteAgentCheck  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        instruction = d.pop("instruction")

        assessment = d.pop("assessment")

        incomplete = d.pop("incomplete")

        confirmed_nothing = d.pop("confirmed_nothing")

        notes = cast(list[str], d.pop("notes", UNSET))

        def _parse_check(data: object) -> AiSiteAgentCheck | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                check_type_1 = AiSiteAgentCheck.from_dict(data)

                return check_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AiSiteAgentCheck | None | Unset, data)

        check = _parse_check(d.pop("check", UNSET))

        ai_site_agent_instruction = cls(
            site_id=site_id,
            instruction=instruction,
            assessment=assessment,
            incomplete=incomplete,
            confirmed_nothing=confirmed_nothing,
            notes=notes,
            check=check,
        )

        ai_site_agent_instruction.additional_properties = d
        return ai_site_agent_instruction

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
