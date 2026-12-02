from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ai_site_agent_finding_context import AiSiteAgentFindingContext


T = TypeVar("T", bound="AiSiteAgentFinding")


@_attrs_define
class AiSiteAgentFinding:
    """
    Attributes:
        code (str):
        severity (str):
        message_key (str): A message key, never a sentence — the console renders it in the reader's language.
        context (AiSiteAgentFindingContext | Unset):
        remedy_key (str | Unset):
    """

    code: str
    severity: str
    message_key: str
    context: AiSiteAgentFindingContext | Unset = UNSET
    remedy_key: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        severity = self.severity

        message_key = self.message_key

        context: dict[str, Any] | Unset = UNSET
        if not isinstance(self.context, Unset):
            context = self.context.to_dict()

        remedy_key = self.remedy_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "severity": severity,
                "message_key": message_key,
            }
        )
        if context is not UNSET:
            field_dict["context"] = context
        if remedy_key is not UNSET:
            field_dict["remedy_key"] = remedy_key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_site_agent_finding_context import AiSiteAgentFindingContext  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        severity = d.pop("severity")

        message_key = d.pop("message_key")

        _context = d.pop("context", UNSET)
        context: AiSiteAgentFindingContext | Unset
        if isinstance(_context, Unset):
            context = UNSET
        else:
            context = AiSiteAgentFindingContext.from_dict(_context)

        remedy_key = d.pop("remedy_key", UNSET)

        ai_site_agent_finding = cls(
            code=code,
            severity=severity,
            message_key=message_key,
            context=context,
            remedy_key=remedy_key,
        )

        ai_site_agent_finding.additional_properties = d
        return ai_site_agent_finding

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
