from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_credential_check_state import AiCredentialCheckState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AiCredentialCheck")


@_attrs_define
class AiCredentialCheck:
    """The result of testing one stored key.

    Attributes:
        ok (bool):
        exercised_prompt (bool): ⭐ Whether a **real call with our own prompts** was made. `false` means we proved only
            that the key authenticates — a narrower claim a screen showing just "working" would erase, and the distinction
            the owner explicitly asked for.
        state (AiCredentialCheckState):
        detail (str | Unset):
        model (str | Unset):
        latency_ms (int | Unset):
    """

    ok: bool
    exercised_prompt: bool
    state: AiCredentialCheckState
    detail: str | Unset = UNSET
    model: str | Unset = UNSET
    latency_ms: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        exercised_prompt = self.exercised_prompt

        state = self.state.value

        detail = self.detail

        model = self.model

        latency_ms = self.latency_ms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ok": ok,
                "exercised_prompt": exercised_prompt,
                "state": state,
            }
        )
        if detail is not UNSET:
            field_dict["detail"] = detail
        if model is not UNSET:
            field_dict["model"] = model
        if latency_ms is not UNSET:
            field_dict["latency_ms"] = latency_ms

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ok = d.pop("ok")

        exercised_prompt = d.pop("exercised_prompt")

        state = AiCredentialCheckState(d.pop("state"))

        detail = d.pop("detail", UNSET)

        model = d.pop("model", UNSET)

        latency_ms = d.pop("latency_ms", UNSET)

        ai_credential_check = cls(
            ok=ok,
            exercised_prompt=exercised_prompt,
            state=state,
            detail=detail,
            model=model,
            latency_ms=latency_ms,
        )

        ai_credential_check.additional_properties = d
        return ai_credential_check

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
