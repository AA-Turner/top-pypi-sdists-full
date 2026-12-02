from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ticket_deflection_finding_severity import TicketDeflectionFindingSeverity

if TYPE_CHECKING:
    from ..models.ticket_deflection_finding_context import TicketDeflectionFindingContext


T = TypeVar("T", bound="TicketDeflectionFinding")


@_attrs_define
class TicketDeflectionFinding:
    """
    Attributes:
        code (str):
        severity (TicketDeflectionFindingSeverity):
        message_key (str): ⛔ A message KEY, never a sentence — the client renders it from its own catalogue, so a
            customer reading Arabic gets Arabic rather than an English sentence inside an Arabic page.
        context (TicketDeflectionFindingContext): Facts the message key interpolates. Never prose.
    """

    code: str
    severity: TicketDeflectionFindingSeverity
    message_key: str
    context: TicketDeflectionFindingContext
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        severity = self.severity.value

        message_key = self.message_key

        context = self.context.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "severity": severity,
                "message_key": message_key,
                "context": context,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ticket_deflection_finding_context import TicketDeflectionFindingContext  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        severity = TicketDeflectionFindingSeverity(d.pop("severity"))

        message_key = d.pop("message_key")

        context = TicketDeflectionFindingContext.from_dict(d.pop("context"))

        ticket_deflection_finding = cls(
            code=code,
            severity=severity,
            message_key=message_key,
            context=context,
        )

        ticket_deflection_finding.additional_properties = d
        return ticket_deflection_finding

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
