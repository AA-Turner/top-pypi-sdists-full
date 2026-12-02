from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_marker_change_status import AdsAnalyticsMarkerChangeStatus
from ..models.ads_analytics_marker_change_who import AdsAnalyticsMarkerChangeWho

if TYPE_CHECKING:
    from ..models.ads_analytics_marker_change_summary import AdsAnalyticsMarkerChangeSummary


T = TypeVar("T", bound="AdsAnalyticsMarkerChange")


@_attrs_define
class AdsAnalyticsMarkerChange:
    """
    Attributes:
        id (UUID):
        connection_id (UUID):
        account (str):
        network (str):
        applied_at (datetime.datetime | None):
        action_class (str):
        summary (AdsAnalyticsMarkerChangeSummary):
        proposed_by (str):
        decided_by (str):
        who (AdsAnalyticsMarkerChangeWho):
        status (AdsAnalyticsMarkerChangeStatus):
        can_undo (bool):
        undo_until (datetime.datetime | None):
    """

    id: UUID
    connection_id: UUID
    account: str
    network: str
    applied_at: datetime.datetime | None
    action_class: str
    summary: AdsAnalyticsMarkerChangeSummary
    proposed_by: str
    decided_by: str
    who: AdsAnalyticsMarkerChangeWho
    status: AdsAnalyticsMarkerChangeStatus
    can_undo: bool
    undo_until: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        account = self.account

        network = self.network

        applied_at: None | str
        if isinstance(self.applied_at, datetime.datetime):
            applied_at = self.applied_at.isoformat()
        else:
            applied_at = self.applied_at

        action_class = self.action_class

        summary = self.summary.to_dict()

        proposed_by = self.proposed_by

        decided_by = self.decided_by

        who = self.who.value

        status = self.status.value

        can_undo = self.can_undo

        undo_until: None | str
        if isinstance(self.undo_until, datetime.datetime):
            undo_until = self.undo_until.isoformat()
        else:
            undo_until = self.undo_until

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "account": account,
                "network": network,
                "applied_at": applied_at,
                "action_class": action_class,
                "summary": summary,
                "proposed_by": proposed_by,
                "decided_by": decided_by,
                "who": who,
                "status": status,
                "can_undo": can_undo,
                "undo_until": undo_until,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_marker_change_summary import AdsAnalyticsMarkerChangeSummary  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        account = d.pop("account")

        network = d.pop("network")

        def _parse_applied_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                applied_at_type_0 = datetime.datetime.fromisoformat(data)

                return applied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        applied_at = _parse_applied_at(d.pop("applied_at"))

        action_class = d.pop("action_class")

        summary = AdsAnalyticsMarkerChangeSummary.from_dict(d.pop("summary"))

        proposed_by = d.pop("proposed_by")

        decided_by = d.pop("decided_by")

        who = AdsAnalyticsMarkerChangeWho(d.pop("who"))

        status = AdsAnalyticsMarkerChangeStatus(d.pop("status"))

        can_undo = d.pop("can_undo")

        def _parse_undo_until(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undo_until_type_0 = datetime.datetime.fromisoformat(data)

                return undo_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        undo_until = _parse_undo_until(d.pop("undo_until"))

        ads_analytics_marker_change = cls(
            id=id,
            connection_id=connection_id,
            account=account,
            network=network,
            applied_at=applied_at,
            action_class=action_class,
            summary=summary,
            proposed_by=proposed_by,
            decided_by=decided_by,
            who=who,
            status=status,
            can_undo=can_undo,
            undo_until=undo_until,
        )

        ads_analytics_marker_change.additional_properties = d
        return ads_analytics_marker_change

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
