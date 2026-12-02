from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_site_agent_check_source import AiSiteAgentCheckSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ai_site_agent_allowance import AiSiteAgentAllowance
    from ..models.ai_site_agent_check_applied_item import AiSiteAgentCheckAppliedItem
    from ..models.ai_site_agent_check_offered_item import AiSiteAgentCheckOfferedItem
    from ..models.ai_site_agent_finding import AiSiteAgentFinding
    from ..models.ai_site_agent_logs import AiSiteAgentLogs


T = TypeVar("T", bound="AiSiteAgentCheck")


@_attrs_define
class AiSiteAgentCheck:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        source (AiSiteAgentCheckSource):
        incomplete (bool): True when any source could not be read or the diagnosis was partial.
        refused (bool):
        logs (AiSiteAgentLogs):
        findings (list[AiSiteAgentFinding]):
        applied (list[AiSiteAgentCheckAppliedItem]): Fixes the AI applied, and under which mode.
        offered (list[AiSiteAgentCheckOfferedItem]): Fixes found but NOT applied, with why. `awaiting_your_approval`
            means the customer asked to be asked; anything else names a refusal.
        refusal_code (str | Unset): `allowance_exhausted` or `not_in_good_standing`.
        refusal_message (str | Unset):
        allowance (AiSiteAgentAllowance | None | Unset):
    """

    site_id: UUID
    source: AiSiteAgentCheckSource
    incomplete: bool
    refused: bool
    logs: AiSiteAgentLogs
    findings: list[AiSiteAgentFinding]
    applied: list[AiSiteAgentCheckAppliedItem]
    offered: list[AiSiteAgentCheckOfferedItem]
    refusal_code: str | Unset = UNSET
    refusal_message: str | Unset = UNSET
    allowance: AiSiteAgentAllowance | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ai_site_agent_allowance import AiSiteAgentAllowance  # noqa: PLC0415

        site_id = str(self.site_id)

        source = self.source.value

        incomplete = self.incomplete

        refused = self.refused

        logs = self.logs.to_dict()

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        applied = []
        for applied_item_data in self.applied:
            applied_item = applied_item_data.to_dict()
            applied.append(applied_item)

        offered = []
        for offered_item_data in self.offered:
            offered_item = offered_item_data.to_dict()
            offered.append(offered_item)

        refusal_code = self.refusal_code

        refusal_message = self.refusal_message

        allowance: dict[str, Any] | None | Unset
        if isinstance(self.allowance, Unset):
            allowance = UNSET
        elif isinstance(self.allowance, AiSiteAgentAllowance):
            allowance = self.allowance.to_dict()
        else:
            allowance = self.allowance

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "source": source,
                "incomplete": incomplete,
                "refused": refused,
                "logs": logs,
                "findings": findings,
                "applied": applied,
                "offered": offered,
            }
        )
        if refusal_code is not UNSET:
            field_dict["refusal_code"] = refusal_code
        if refusal_message is not UNSET:
            field_dict["refusal_message"] = refusal_message
        if allowance is not UNSET:
            field_dict["allowance"] = allowance

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_site_agent_allowance import AiSiteAgentAllowance  # noqa: PLC0415
        from ..models.ai_site_agent_check_applied_item import AiSiteAgentCheckAppliedItem  # noqa: PLC0415
        from ..models.ai_site_agent_check_offered_item import AiSiteAgentCheckOfferedItem  # noqa: PLC0415
        from ..models.ai_site_agent_finding import AiSiteAgentFinding  # noqa: PLC0415
        from ..models.ai_site_agent_logs import AiSiteAgentLogs  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        source = AiSiteAgentCheckSource(d.pop("source"))

        incomplete = d.pop("incomplete")

        refused = d.pop("refused")

        logs = AiSiteAgentLogs.from_dict(d.pop("logs"))

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = AiSiteAgentFinding.from_dict(findings_item_data)

            findings.append(findings_item)

        applied = []
        _applied = d.pop("applied")
        for applied_item_data in _applied:
            applied_item = AiSiteAgentCheckAppliedItem.from_dict(applied_item_data)

            applied.append(applied_item)

        offered = []
        _offered = d.pop("offered")
        for offered_item_data in _offered:
            offered_item = AiSiteAgentCheckOfferedItem.from_dict(offered_item_data)

            offered.append(offered_item)

        refusal_code = d.pop("refusal_code", UNSET)

        refusal_message = d.pop("refusal_message", UNSET)

        def _parse_allowance(data: object) -> AiSiteAgentAllowance | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                allowance_type_1 = AiSiteAgentAllowance.from_dict(data)

                return allowance_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AiSiteAgentAllowance | None | Unset, data)

        allowance = _parse_allowance(d.pop("allowance", UNSET))

        ai_site_agent_check = cls(
            site_id=site_id,
            source=source,
            incomplete=incomplete,
            refused=refused,
            logs=logs,
            findings=findings,
            applied=applied,
            offered=offered,
            refusal_code=refusal_code,
            refusal_message=refusal_message,
            allowance=allowance,
        )

        ai_site_agent_check.additional_properties = d
        return ai_site_agent_check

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
