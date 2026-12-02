from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AiSurface")


@_attrs_define
class AiSurface:
    """
    Attributes:
        key (str): Stable identifier — `assistant`, `ticket_triage`, `staff_agent`.
        label (str):
        env (str): The dial an operator would turn **for this surface** — always its own variable, never the one a
            borrowed value happened to come from. ⛔ Rendering the source here instead produced an admin row reading
            `ZINN_TICKET_TRIAGE_MODEL` beside the badge *"Has its own setting"*: a variable name and a badge contradicting
            each other, on the one screen whose job is to say which dial to turn.
        source_env (str): Where the current value actually came from, when that is **another** surface's variable. Empty
            when it is this surface's own dial, or when nothing is set anywhere. Read it together with `inherited`.
        configured (str): What is set, or `""` when nobody has chosen. ⛔ `""` is a statement about our
            **configuration**, not a model — which is why `effective` exists beside it.
        effective (str): What the next call on this surface would actually run on.
        inherited (bool): `true` when this surface has **no dial of its own** and rides another's. The staff agent calls
            the ticket-triage driver, so changing the model a staff member's agent uses means changing the model that
            classifies tickets — one variable, two products. Reporting it as though it had its own setting would be a lie
            that reads as a feature.
    """

    key: str
    label: str
    env: str
    source_env: str
    configured: str
    effective: str
    inherited: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        label = self.label

        env = self.env

        source_env = self.source_env

        configured = self.configured

        effective = self.effective

        inherited = self.inherited

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "label": label,
                "env": env,
                "source_env": source_env,
                "configured": configured,
                "effective": effective,
                "inherited": inherited,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        label = d.pop("label")

        env = d.pop("env")

        source_env = d.pop("source_env")

        configured = d.pop("configured")

        effective = d.pop("effective")

        inherited = d.pop("inherited")

        ai_surface = cls(
            key=key,
            label=label,
            env=env,
            source_env=source_env,
            configured=configured,
            effective=effective,
            inherited=inherited,
        )

        ai_surface.additional_properties = d
        return ai_surface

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
