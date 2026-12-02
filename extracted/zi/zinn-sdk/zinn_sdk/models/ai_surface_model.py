from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_surface_model_reason import AiSurfaceModelReason

T = TypeVar("T", bound="AiSurfaceModel")


@_attrs_define
class AiSurfaceModel:
    """One platform AI surface and the model it currently resolves to. `reason` distinguishes an honoured override from a
    measured ranking from an unbenched fallback; `override_honoured` is false when an operator set the surface's env var
    to a model that is not on its approved candidate list, which is otherwise indistinguishable from the override having
    been applied.

        Attributes:
            surface (str):  Example: ticket_triage.
            label (str):  Example: Support ticket triage.
            provider (str):  Example: anthropic.
            model (str):  Example: claude-haiku-4-5.
            reason (AiSurfaceModelReason): owner_ruling = the surface is pinned to one model by a verbatim owner ruling
                (2026-10-17: support, chat and triage on claude-opus-5-5).
            customer_facing (bool):
            env_override (str):  Example: ZINN_TICKET_TRIAGE_MODEL.
            override_value (str):
            override_honoured (bool):
            candidates (list[str]):
            max_output_tokens (int):
            measured_cost_usd (str): USD for this surface's representative eval workload, MEASURED on our own vendor account
                rather than derived from a published per-token price. A string, not a number, so the precision survives JSON.
                Example: 0.00278100.
            measured_at (str):
            eval_score (float | None):
    """

    surface: str
    label: str
    provider: str
    model: str
    reason: AiSurfaceModelReason
    customer_facing: bool
    env_override: str
    override_value: str
    override_honoured: bool
    candidates: list[str]
    max_output_tokens: int
    measured_cost_usd: str
    measured_at: str
    eval_score: float | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        surface = self.surface

        label = self.label

        provider = self.provider

        model = self.model

        reason = self.reason.value

        customer_facing = self.customer_facing

        env_override = self.env_override

        override_value = self.override_value

        override_honoured = self.override_honoured

        candidates = self.candidates

        max_output_tokens = self.max_output_tokens

        measured_cost_usd = self.measured_cost_usd

        measured_at = self.measured_at

        eval_score: float | None
        eval_score = self.eval_score

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "surface": surface,
                "label": label,
                "provider": provider,
                "model": model,
                "reason": reason,
                "customer_facing": customer_facing,
                "env_override": env_override,
                "override_value": override_value,
                "override_honoured": override_honoured,
                "candidates": candidates,
                "max_output_tokens": max_output_tokens,
                "measured_cost_usd": measured_cost_usd,
                "measured_at": measured_at,
                "eval_score": eval_score,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        surface = d.pop("surface")

        label = d.pop("label")

        provider = d.pop("provider")

        model = d.pop("model")

        reason = AiSurfaceModelReason(d.pop("reason"))

        customer_facing = d.pop("customer_facing")

        env_override = d.pop("env_override")

        override_value = d.pop("override_value")

        override_honoured = d.pop("override_honoured")

        candidates = cast(list[str], d.pop("candidates"))

        max_output_tokens = d.pop("max_output_tokens")

        measured_cost_usd = d.pop("measured_cost_usd")

        measured_at = d.pop("measured_at")

        def _parse_eval_score(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        eval_score = _parse_eval_score(d.pop("eval_score"))

        ai_surface_model = cls(
            surface=surface,
            label=label,
            provider=provider,
            model=model,
            reason=reason,
            customer_facing=customer_facing,
            env_override=env_override,
            override_value=override_value,
            override_honoured=override_honoured,
            candidates=candidates,
            max_output_tokens=max_output_tokens,
            measured_cost_usd=measured_cost_usd,
            measured_at=measured_at,
            eval_score=eval_score,
        )

        ai_surface_model.additional_properties = d
        return ai_surface_model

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
