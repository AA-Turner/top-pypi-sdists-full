from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_tracking_events_summary_adjustments import AdsTrackingEventsSummaryAdjustments


T = TypeVar("T", bound="AdsTrackingEventsSummary")


@_attrs_define
class AdsTrackingEventsSummary:
    """
    Attributes:
        network (str):
        accepted (int):
        rejected (int):
        waiting (int):
        not_sendable (int):
        adjustments (AdsTrackingEventsSummaryAdjustments): Value corrections by status (`pending`, `sent`, `failed`,
            `closed`).
    """

    network: str
    accepted: int
    rejected: int
    waiting: int
    not_sendable: int
    adjustments: AdsTrackingEventsSummaryAdjustments
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        network = self.network

        accepted = self.accepted

        rejected = self.rejected

        waiting = self.waiting

        not_sendable = self.not_sendable

        adjustments = self.adjustments.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "network": network,
                "accepted": accepted,
                "rejected": rejected,
                "waiting": waiting,
                "not_sendable": not_sendable,
                "adjustments": adjustments,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_events_summary_adjustments import AdsTrackingEventsSummaryAdjustments  # noqa: PLC0415

        d = dict(src_dict)
        network = d.pop("network")

        accepted = d.pop("accepted")

        rejected = d.pop("rejected")

        waiting = d.pop("waiting")

        not_sendable = d.pop("not_sendable")

        adjustments = AdsTrackingEventsSummaryAdjustments.from_dict(d.pop("adjustments"))

        ads_tracking_events_summary = cls(
            network=network,
            accepted=accepted,
            rejected=rejected,
            waiting=waiting,
            not_sendable=not_sendable,
            adjustments=adjustments,
        )

        ads_tracking_events_summary.additional_properties = d
        return ads_tracking_events_summary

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
