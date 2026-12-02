from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RetryAdsTrackingGivenUpResponse200")


@_attrs_define
class RetryAdsTrackingGivenUpResponse200:
    """
    Attributes:
        connection_id (UUID):
        requeued (int): Uploads put back to pending by this call.
        started (bool): The tracking check workflow started.
        given_up (int): Uploads still given up after this call.
    """

    connection_id: UUID
    requeued: int
    started: bool
    given_up: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        requeued = self.requeued

        started = self.started

        given_up = self.given_up

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "requeued": requeued,
                "started": started,
                "given_up": given_up,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        requeued = d.pop("requeued")

        started = d.pop("started")

        given_up = d.pop("given_up")

        retry_ads_tracking_given_up_response_200 = cls(
            connection_id=connection_id,
            requeued=requeued,
            started=started,
            given_up=given_up,
        )

        retry_ads_tracking_given_up_response_200.additional_properties = d
        return retry_ads_tracking_given_up_response_200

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
