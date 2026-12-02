from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_analytics_marker_google_change_actor import AdsAnalyticsMarkerGoogleChangeActor
from ..models.ads_analytics_marker_google_change_verdict import AdsAnalyticsMarkerGoogleChangeVerdict

T = TypeVar("T", bound="AdsAnalyticsMarkerGoogleChange")


@_attrs_define
class AdsAnalyticsMarkerGoogleChange:
    """
    Attributes:
        id (UUID):
        connection_id (UUID):
        account (str):
        network (str):
        changed_at (datetime.datetime):
        actor (AdsAnalyticsMarkerGoogleChangeActor):
        resource_type (str):
        operation (str):
        changed_fields (list[str]):
        verdict (AdsAnalyticsMarkerGoogleChangeVerdict):
        undoable (bool):
        undo_requested (bool):
    """

    id: UUID
    connection_id: UUID
    account: str
    network: str
    changed_at: datetime.datetime
    actor: AdsAnalyticsMarkerGoogleChangeActor
    resource_type: str
    operation: str
    changed_fields: list[str]
    verdict: AdsAnalyticsMarkerGoogleChangeVerdict
    undoable: bool
    undo_requested: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        account = self.account

        network = self.network

        changed_at = self.changed_at.isoformat()

        actor = self.actor.value

        resource_type = self.resource_type

        operation = self.operation

        changed_fields = self.changed_fields

        verdict = self.verdict.value

        undoable = self.undoable

        undo_requested = self.undo_requested

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "account": account,
                "network": network,
                "changed_at": changed_at,
                "actor": actor,
                "resource_type": resource_type,
                "operation": operation,
                "changed_fields": changed_fields,
                "verdict": verdict,
                "undoable": undoable,
                "undo_requested": undo_requested,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        account = d.pop("account")

        network = d.pop("network")

        changed_at = datetime.datetime.fromisoformat(d.pop("changed_at"))

        actor = AdsAnalyticsMarkerGoogleChangeActor(d.pop("actor"))

        resource_type = d.pop("resource_type")

        operation = d.pop("operation")

        changed_fields = cast(list[str], d.pop("changed_fields"))

        verdict = AdsAnalyticsMarkerGoogleChangeVerdict(d.pop("verdict"))

        undoable = d.pop("undoable")

        undo_requested = d.pop("undo_requested")

        ads_analytics_marker_google_change = cls(
            id=id,
            connection_id=connection_id,
            account=account,
            network=network,
            changed_at=changed_at,
            actor=actor,
            resource_type=resource_type,
            operation=operation,
            changed_fields=changed_fields,
            verdict=verdict,
            undoable=undoable,
            undo_requested=undo_requested,
        )

        ads_analytics_marker_google_change.additional_properties = d
        return ads_analytics_marker_google_change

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
