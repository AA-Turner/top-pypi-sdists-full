from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_site_agent_log_source_source import AiSiteAgentLogSourceSource
from ..models.ai_site_agent_log_source_state import AiSiteAgentLogSourceState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ai_site_agent_log_source_masked import AiSiteAgentLogSourceMasked


T = TypeVar("T", bound="AiSiteAgentLogSource")


@_attrs_define
class AiSiteAgentLogSource:
    """
    Attributes:
        source (AiSiteAgentLogSourceSource):
        state (AiSiteAgentLogSourceState): `ok` means we read it. `unavailable` means we could not — which is NOT a
            clean bill of health and must never be rendered as one. `denied` means the read was refused.
        lines (int):
        truncated (bool): True when older lines were dropped to fit.
        reason (str | Unset): Why, when the state is not `ok`. For example `logging_disabled` (the server is not
            recording slow queries at all), `not_exposed_by_vendor`, `log_not_present`.
        masked (AiSiteAgentLogSourceMasked | Unset): How many runs of each kind were masked — `ip`, `email`, `secret`,
            `token`, `key`, `card`. Surfaced so a customer can see what was removed and why their log differs from the raw
            file.
        text (str | Unset): The redacted log text. Empty unless `state` is `ok`.
    """

    source: AiSiteAgentLogSourceSource
    state: AiSiteAgentLogSourceState
    lines: int
    truncated: bool
    reason: str | Unset = UNSET
    masked: AiSiteAgentLogSourceMasked | Unset = UNSET
    text: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source.value

        state = self.state.value

        lines = self.lines

        truncated = self.truncated

        reason = self.reason

        masked: dict[str, Any] | Unset = UNSET
        if not isinstance(self.masked, Unset):
            masked = self.masked.to_dict()

        text = self.text

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "state": state,
                "lines": lines,
                "truncated": truncated,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if masked is not UNSET:
            field_dict["masked"] = masked
        if text is not UNSET:
            field_dict["text"] = text

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_site_agent_log_source_masked import AiSiteAgentLogSourceMasked  # noqa: PLC0415

        d = dict(src_dict)
        source = AiSiteAgentLogSourceSource(d.pop("source"))

        state = AiSiteAgentLogSourceState(d.pop("state"))

        lines = d.pop("lines")

        truncated = d.pop("truncated")

        reason = d.pop("reason", UNSET)

        _masked = d.pop("masked", UNSET)
        masked: AiSiteAgentLogSourceMasked | Unset
        if isinstance(_masked, Unset):
            masked = UNSET
        else:
            masked = AiSiteAgentLogSourceMasked.from_dict(_masked)

        text = d.pop("text", UNSET)

        ai_site_agent_log_source = cls(
            source=source,
            state=state,
            lines=lines,
            truncated=truncated,
            reason=reason,
            masked=masked,
            text=text,
        )

        ai_site_agent_log_source.additional_properties = d
        return ai_site_agent_log_source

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
