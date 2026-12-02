from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_tracking_event_network_verdict import AdsTrackingEventNetworkVerdict

if TYPE_CHECKING:
    from ..models.ads_tracking_event_network_adjustments_item import AdsTrackingEventNetworkAdjustmentsItem


T = TypeVar("T", bound="AdsTrackingEventNetwork")


@_attrs_define
class AdsTrackingEventNetwork:
    """
    Attributes:
        connection_id (UUID):
        network (str):
        account (str): The ad account's label, else its id.
        verdict (AdsTrackingEventNetworkVerdict):
        reason (str): The network's refusal, or why it cannot be sent.
        upload_action (str):
        has_click_id (bool):
        has_email_hash (bool):
        attempted_at (datetime.datetime | None):
        accepted_at (datetime.datetime | None):
        adjustments (list[AdsTrackingEventNetworkAdjustmentsItem]):
    """

    connection_id: UUID
    network: str
    account: str
    verdict: AdsTrackingEventNetworkVerdict
    reason: str
    upload_action: str
    has_click_id: bool
    has_email_hash: bool
    attempted_at: datetime.datetime | None
    accepted_at: datetime.datetime | None
    adjustments: list[AdsTrackingEventNetworkAdjustmentsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        network = self.network

        account = self.account

        verdict = self.verdict.value

        reason = self.reason

        upload_action = self.upload_action

        has_click_id = self.has_click_id

        has_email_hash = self.has_email_hash

        attempted_at: None | str
        if isinstance(self.attempted_at, datetime.datetime):
            attempted_at = self.attempted_at.isoformat()
        else:
            attempted_at = self.attempted_at

        accepted_at: None | str
        if isinstance(self.accepted_at, datetime.datetime):
            accepted_at = self.accepted_at.isoformat()
        else:
            accepted_at = self.accepted_at

        adjustments = []
        for adjustments_item_data in self.adjustments:
            adjustments_item = adjustments_item_data.to_dict()
            adjustments.append(adjustments_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "network": network,
                "account": account,
                "verdict": verdict,
                "reason": reason,
                "upload_action": upload_action,
                "has_click_id": has_click_id,
                "has_email_hash": has_email_hash,
                "attempted_at": attempted_at,
                "accepted_at": accepted_at,
                "adjustments": adjustments,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_event_network_adjustments_item import AdsTrackingEventNetworkAdjustmentsItem  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        network = d.pop("network")

        account = d.pop("account")

        verdict = AdsTrackingEventNetworkVerdict(d.pop("verdict"))

        reason = d.pop("reason")

        upload_action = d.pop("upload_action")

        has_click_id = d.pop("has_click_id")

        has_email_hash = d.pop("has_email_hash")

        def _parse_attempted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        attempted_at = _parse_attempted_at(d.pop("attempted_at"))

        def _parse_accepted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                accepted_at_type_0 = datetime.datetime.fromisoformat(data)

                return accepted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        accepted_at = _parse_accepted_at(d.pop("accepted_at"))

        adjustments = []
        _adjustments = d.pop("adjustments")
        for adjustments_item_data in _adjustments:
            adjustments_item = AdsTrackingEventNetworkAdjustmentsItem.from_dict(adjustments_item_data)

            adjustments.append(adjustments_item)

        ads_tracking_event_network = cls(
            connection_id=connection_id,
            network=network,
            account=account,
            verdict=verdict,
            reason=reason,
            upload_action=upload_action,
            has_click_id=has_click_id,
            has_email_hash=has_email_hash,
            attempted_at=attempted_at,
            accepted_at=accepted_at,
            adjustments=adjustments,
        )

        ads_tracking_event_network.additional_properties = d
        return ads_tracking_event_network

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
