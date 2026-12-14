from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_starting_audit_status import SeoAutopilotStartingAuditStatus

if TYPE_CHECKING:
    from ..models.seo_autopilot_starting_audit_part import SeoAutopilotStartingAuditPart


T = TypeVar("T", bound="SeoAutopilotStartingAudit")


@_attrs_define
class SeoAutopilotStartingAudit:
    """
    Attributes:
        id (UUID):
        status (SeoAutopilotStartingAuditStatus):
        started_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
        backlinks (None | SeoAutopilotStartingAuditPart): The brand's backlink and anchor profile, read once with the
            starting audit (G1); null until it has run. Read it at `/v1/visibility/audits/{id}`.
        competitors (None | SeoAutopilotStartingAuditPart): Who ranks for the brand's phrases (the competitor top-10),
            read once with the starting audit (G1); null until it has run. Read it at `/v1/visibility/audits/{id}`.
    """

    id: UUID
    status: SeoAutopilotStartingAuditStatus
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    backlinks: None | SeoAutopilotStartingAuditPart
    competitors: None | SeoAutopilotStartingAuditPart
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_autopilot_starting_audit_part import SeoAutopilotStartingAuditPart  # noqa: PLC0415

        id = str(self.id)

        status = self.status.value

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        backlinks: dict[str, Any] | None
        if isinstance(self.backlinks, SeoAutopilotStartingAuditPart):
            backlinks = self.backlinks.to_dict()
        else:
            backlinks = self.backlinks

        competitors: dict[str, Any] | None
        if isinstance(self.competitors, SeoAutopilotStartingAuditPart):
            competitors = self.competitors.to_dict()
        else:
            competitors = self.competitors

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "started_at": started_at,
                "finished_at": finished_at,
                "backlinks": backlinks,
                "competitors": competitors,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_starting_audit_part import SeoAutopilotStartingAuditPart  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = SeoAutopilotStartingAuditStatus(d.pop("status"))

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("started_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        def _parse_backlinks(data: object) -> None | SeoAutopilotStartingAuditPart:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                backlinks_type_1 = SeoAutopilotStartingAuditPart.from_dict(data)

                return backlinks_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotStartingAuditPart, data)

        backlinks = _parse_backlinks(d.pop("backlinks"))

        def _parse_competitors(data: object) -> None | SeoAutopilotStartingAuditPart:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                competitors_type_1 = SeoAutopilotStartingAuditPart.from_dict(data)

                return competitors_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotStartingAuditPart, data)

        competitors = _parse_competitors(d.pop("competitors"))

        seo_autopilot_starting_audit = cls(
            id=id,
            status=status,
            started_at=started_at,
            finished_at=finished_at,
            backlinks=backlinks,
            competitors=competitors,
        )

        seo_autopilot_starting_audit.additional_properties = d
        return seo_autopilot_starting_audit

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
