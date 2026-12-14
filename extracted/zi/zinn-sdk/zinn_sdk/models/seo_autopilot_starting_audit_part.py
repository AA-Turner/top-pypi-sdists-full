from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_starting_audit_part_status import SeoAutopilotStartingAuditPartStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_autopilot_anchor_profile import SeoAutopilotAnchorProfile


T = TypeVar("T", bound="SeoAutopilotStartingAuditPart")


@_attrs_define
class SeoAutopilotStartingAuditPart:
    """
    Attributes:
        id (UUID):
        status (SeoAutopilotStartingAuditPartStatus):
        started_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
        anchors (None | SeoAutopilotAnchorProfile | Unset): Backlinks part only (ANCH-a): the anchor-text mix of the
            links pointing at the brand's site, read once with the starting audit. Null before it was read.
    """

    id: UUID
    status: SeoAutopilotStartingAuditPartStatus
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    anchors: None | SeoAutopilotAnchorProfile | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_autopilot_anchor_profile import SeoAutopilotAnchorProfile  # noqa: PLC0415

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

        anchors: dict[str, Any] | None | Unset
        if isinstance(self.anchors, Unset):
            anchors = UNSET
        elif isinstance(self.anchors, SeoAutopilotAnchorProfile):
            anchors = self.anchors.to_dict()
        else:
            anchors = self.anchors

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "started_at": started_at,
                "finished_at": finished_at,
            }
        )
        if anchors is not UNSET:
            field_dict["anchors"] = anchors

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_anchor_profile import SeoAutopilotAnchorProfile  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = SeoAutopilotStartingAuditPartStatus(d.pop("status"))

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

        def _parse_anchors(data: object) -> None | SeoAutopilotAnchorProfile | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                anchors_type_1 = SeoAutopilotAnchorProfile.from_dict(data)

                return anchors_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotAnchorProfile | Unset, data)

        anchors = _parse_anchors(d.pop("anchors", UNSET))

        seo_autopilot_starting_audit_part = cls(
            id=id,
            status=status,
            started_at=started_at,
            finished_at=finished_at,
            anchors=anchors,
        )

        seo_autopilot_starting_audit_part.additional_properties = d
        return seo_autopilot_starting_audit_part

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
