from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.incident_step_outcome import IncidentStepOutcome
from ..models.incident_step_step import IncidentStepStep

if TYPE_CHECKING:
    from ..models.incident_step_detail import IncidentStepDetail


T = TypeVar("T", bound="IncidentStep")


@_attrs_define
class IncidentStep:
    """
    Attributes:
        id (UUID):
        at (datetime.datetime):
        step (IncidentStepStep):
        actor (str): `hook:<detector>`, `alertmanager`, `responder`, `ai:<model>` or a staff e-mail.
        outcome (IncidentStepOutcome):
        summary (str):
        detail (IncidentStepDetail):
    """

    id: UUID
    at: datetime.datetime
    step: IncidentStepStep
    actor: str
    outcome: IncidentStepOutcome
    summary: str
    detail: IncidentStepDetail
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        at = self.at.isoformat()

        step = self.step.value

        actor = self.actor

        outcome = self.outcome.value

        summary = self.summary

        detail = self.detail.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "at": at,
                "step": step,
                "actor": actor,
                "outcome": outcome,
                "summary": summary,
                "detail": detail,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.incident_step_detail import IncidentStepDetail  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        at = datetime.datetime.fromisoformat(d.pop("at"))

        step = IncidentStepStep(d.pop("step"))

        actor = d.pop("actor")

        outcome = IncidentStepOutcome(d.pop("outcome"))

        summary = d.pop("summary")

        detail = IncidentStepDetail.from_dict(d.pop("detail"))

        incident_step = cls(
            id=id,
            at=at,
            step=step,
            actor=actor,
            outcome=outcome,
            summary=summary,
            detail=detail,
        )

        incident_step.additional_properties = d
        return incident_step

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
