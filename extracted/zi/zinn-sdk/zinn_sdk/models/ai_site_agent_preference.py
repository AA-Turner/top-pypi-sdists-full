from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_site_agent_mode import AiSiteAgentMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="AiSiteAgentPreference")


@_attrs_define
class AiSiteAgentPreference:
    """
    Attributes:
        action (str): The fix this row is about — an agent action key or a support remedy key.
        requested (AiSiteAgentMode): What the customer wants the AI to do about one kind of fix. `ask` proposes it and
            waits for a button; `canary` applies it to one site and checks the result; `auto` applies it and reports
            afterwards.
        effective (AiSiteAgentMode): What the customer wants the AI to do about one kind of fix. `ask` proposes it and
            waits for a button; `canary` applies it to one site and checks the result; `auto` applies it and reports
            afterwards.
        ceiling (AiSiteAgentMode): What the customer wants the AI to do about one kind of fix. `ask` proposes it and
            waits for a button; `canary` applies it to one site and checks the result; `auto` applies it and reports
            afterwards.
        clamped (bool): True when the customer asked for more than the ceiling allows. The screen must say so —
            otherwise their choice looks as though it did not register.
        reason (str | Unset): Why the ceiling is where it is, in words a customer reads.
    """

    action: str
    requested: AiSiteAgentMode
    effective: AiSiteAgentMode
    ceiling: AiSiteAgentMode
    clamped: bool
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action

        requested = self.requested.value

        effective = self.effective.value

        ceiling = self.ceiling.value

        clamped = self.clamped

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "requested": requested,
                "effective": effective,
                "ceiling": ceiling,
                "clamped": clamped,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = d.pop("action")

        requested = AiSiteAgentMode(d.pop("requested"))

        effective = AiSiteAgentMode(d.pop("effective"))

        ceiling = AiSiteAgentMode(d.pop("ceiling"))

        clamped = d.pop("clamped")

        reason = d.pop("reason", UNSET)

        ai_site_agent_preference = cls(
            action=action,
            requested=requested,
            effective=effective,
            ceiling=ceiling,
            clamped=clamped,
            reason=reason,
        )

        ai_site_agent_preference.additional_properties = d
        return ai_site_agent_preference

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
