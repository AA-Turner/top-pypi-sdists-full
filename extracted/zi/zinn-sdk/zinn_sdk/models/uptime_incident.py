from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.uptime_incident_reason import UptimeIncidentReason
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.uptime_incident_story import UptimeIncidentStory


T = TypeVar("T", bound="UptimeIncident")


@_attrs_define
class UptimeIncident:
    """
    Attributes:
        id (UUID):
        started_at (datetime.datetime):
        reason (UptimeIncidentReason): `heartbeat` = a heartbeat monitor's job did not ping in time; `record` (B) = a
            DNS monitor's name resolved but no record of the type held `expect_text`.
        ended_at (datetime.datetime | None | Unset): null while the outage is still going.
        status_code (int | None | Unset):
        detail (str | Unset): An authored, customer-safe sentence built from `reason` — never an upstream error string,
            which can carry an internal hostname or a path.
        confirmed_by (list[str] | Unset): Which vantage points agreed the address was unreachable, e.g. `edge:FRA`.
            Stored rather than inferred, so an incident opened on a single vantage is visibly weaker evidence than one two
            locations agreed on.
        escalated_at (datetime.datetime | None | Unset): When this outage was escalated to the monitor's escalation
            destinations; null if it never was. An outage escalates at most once.
        story (UptimeIncidentStory | Unset): The plain account of this outage, built only from recorded facts. Each step
            is `{code, at, params}`; the client renders the sentence for `code` in the customer's language. No supplier is
            ever named (vantages are a count).
    """

    id: UUID
    started_at: datetime.datetime
    reason: UptimeIncidentReason
    ended_at: datetime.datetime | None | Unset = UNSET
    status_code: int | None | Unset = UNSET
    detail: str | Unset = UNSET
    confirmed_by: list[str] | Unset = UNSET
    escalated_at: datetime.datetime | None | Unset = UNSET
    story: UptimeIncidentStory | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        started_at = self.started_at.isoformat()

        reason = self.reason.value

        ended_at: None | str | Unset
        if isinstance(self.ended_at, Unset):
            ended_at = UNSET
        elif isinstance(self.ended_at, datetime.datetime):
            ended_at = self.ended_at.isoformat()
        else:
            ended_at = self.ended_at

        status_code: int | None | Unset
        if isinstance(self.status_code, Unset):
            status_code = UNSET
        else:
            status_code = self.status_code

        detail = self.detail

        confirmed_by: list[str] | Unset = UNSET
        if not isinstance(self.confirmed_by, Unset):
            confirmed_by = self.confirmed_by

        escalated_at: None | str | Unset
        if isinstance(self.escalated_at, Unset):
            escalated_at = UNSET
        elif isinstance(self.escalated_at, datetime.datetime):
            escalated_at = self.escalated_at.isoformat()
        else:
            escalated_at = self.escalated_at

        story: dict[str, Any] | Unset = UNSET
        if not isinstance(self.story, Unset):
            story = self.story.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "started_at": started_at,
                "reason": reason,
            }
        )
        if ended_at is not UNSET:
            field_dict["ended_at"] = ended_at
        if status_code is not UNSET:
            field_dict["status_code"] = status_code
        if detail is not UNSET:
            field_dict["detail"] = detail
        if confirmed_by is not UNSET:
            field_dict["confirmed_by"] = confirmed_by
        if escalated_at is not UNSET:
            field_dict["escalated_at"] = escalated_at
        if story is not UNSET:
            field_dict["story"] = story

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.uptime_incident_story import UptimeIncidentStory  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        reason = UptimeIncidentReason(d.pop("reason"))

        def _parse_ended_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ended_at_type_0 = datetime.datetime.fromisoformat(data)

                return ended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        ended_at = _parse_ended_at(d.pop("ended_at", UNSET))

        def _parse_status_code(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        status_code = _parse_status_code(d.pop("status_code", UNSET))

        detail = d.pop("detail", UNSET)

        confirmed_by = cast(list[str], d.pop("confirmed_by", UNSET))

        def _parse_escalated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                escalated_at_type_0 = datetime.datetime.fromisoformat(data)

                return escalated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        escalated_at = _parse_escalated_at(d.pop("escalated_at", UNSET))

        _story = d.pop("story", UNSET)
        story: UptimeIncidentStory | Unset
        if isinstance(_story, Unset):
            story = UNSET
        else:
            story = UptimeIncidentStory.from_dict(_story)

        uptime_incident = cls(
            id=id,
            started_at=started_at,
            reason=reason,
            ended_at=ended_at,
            status_code=status_code,
            detail=detail,
            confirmed_by=confirmed_by,
            escalated_at=escalated_at,
            story=story,
        )

        uptime_incident.additional_properties = d
        return uptime_incident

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
