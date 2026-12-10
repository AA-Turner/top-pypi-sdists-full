from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.uptime_incident_story_data_affected import UptimeIncidentStoryDataAffected

if TYPE_CHECKING:
    from ..models.uptime_incident_story_steps_item import UptimeIncidentStoryStepsItem


T = TypeVar("T", bound="UptimeIncidentStory")


@_attrs_define
class UptimeIncidentStory:
    """P7-259: the plain account of this outage, built only from recorded facts. Each step is `{code, at, params}`; the
    client renders the sentence for `code` in the customer's language. No supplier is ever named (vantages are a count).

        Attributes:
            incident_id (UUID):
            steps (list[UptimeIncidentStoryStepsItem]):
            open_ (bool):
            data_affected (UptimeIncidentStoryDataAffected):
            weak_evidence (bool):
            credit_available (bool): An uptime credit can be claimed; stated, never pushed.
    """

    incident_id: UUID
    steps: list[UptimeIncidentStoryStepsItem]
    open_: bool
    data_affected: UptimeIncidentStoryDataAffected
    weak_evidence: bool
    credit_available: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        incident_id = str(self.incident_id)

        steps = []
        for steps_item_data in self.steps:
            steps_item = steps_item_data.to_dict()
            steps.append(steps_item)

        open_ = self.open_

        data_affected = self.data_affected.value

        weak_evidence = self.weak_evidence

        credit_available = self.credit_available

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "incident_id": incident_id,
                "steps": steps,
                "open": open_,
                "data_affected": data_affected,
                "weak_evidence": weak_evidence,
                "credit_available": credit_available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.uptime_incident_story_steps_item import UptimeIncidentStoryStepsItem  # noqa: PLC0415

        d = dict(src_dict)
        incident_id = UUID(d.pop("incident_id"))

        steps = []
        _steps = d.pop("steps")
        for steps_item_data in _steps:
            steps_item = UptimeIncidentStoryStepsItem.from_dict(steps_item_data)

            steps.append(steps_item)

        open_ = d.pop("open")

        data_affected = UptimeIncidentStoryDataAffected(d.pop("data_affected"))

        weak_evidence = d.pop("weak_evidence")

        credit_available = d.pop("credit_available")

        uptime_incident_story = cls(
            incident_id=incident_id,
            steps=steps,
            open_=open_,
            data_affected=data_affected,
            weak_evidence=weak_evidence,
            credit_available=credit_available,
        )

        uptime_incident_story.additional_properties = d
        return uptime_incident_story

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
