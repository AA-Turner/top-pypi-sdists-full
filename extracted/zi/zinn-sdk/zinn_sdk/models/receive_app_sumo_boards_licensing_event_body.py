from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.receive_app_sumo_boards_licensing_event_body_extra import ReceiveAppSumoBoardsLicensingEventBodyExtra


T = TypeVar("T", bound="ReceiveAppSumoBoardsLicensingEventBody")


@_attrs_define
class ReceiveAppSumoBoardsLicensingEventBody:
    """
    Attributes:
        license_key (str):
        event (str):
        prev_license_key (str | Unset):
        created_at (int | Unset):
        event_timestamp (int | Unset):
        license_status (str | Unset):
        tier (int | Unset):
        test (bool | Unset):
        extra (ReceiveAppSumoBoardsLicensingEventBodyExtra | Unset):
    """

    license_key: str
    event: str
    prev_license_key: str | Unset = UNSET
    created_at: int | Unset = UNSET
    event_timestamp: int | Unset = UNSET
    license_status: str | Unset = UNSET
    tier: int | Unset = UNSET
    test: bool | Unset = UNSET
    extra: ReceiveAppSumoBoardsLicensingEventBodyExtra | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        license_key = self.license_key

        event = self.event

        prev_license_key = self.prev_license_key

        created_at = self.created_at

        event_timestamp = self.event_timestamp

        license_status = self.license_status

        tier = self.tier

        test = self.test

        extra: dict[str, Any] | Unset = UNSET
        if not isinstance(self.extra, Unset):
            extra = self.extra.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "license_key": license_key,
                "event": event,
            }
        )
        if prev_license_key is not UNSET:
            field_dict["prev_license_key"] = prev_license_key
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if event_timestamp is not UNSET:
            field_dict["event_timestamp"] = event_timestamp
        if license_status is not UNSET:
            field_dict["license_status"] = license_status
        if tier is not UNSET:
            field_dict["tier"] = tier
        if test is not UNSET:
            field_dict["test"] = test
        if extra is not UNSET:
            field_dict["extra"] = extra

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.receive_app_sumo_boards_licensing_event_body_extra import (
            ReceiveAppSumoBoardsLicensingEventBodyExtra,  # noqa: PLC0415
        )

        d = dict(src_dict)
        license_key = d.pop("license_key")

        event = d.pop("event")

        prev_license_key = d.pop("prev_license_key", UNSET)

        created_at = d.pop("created_at", UNSET)

        event_timestamp = d.pop("event_timestamp", UNSET)

        license_status = d.pop("license_status", UNSET)

        tier = d.pop("tier", UNSET)

        test = d.pop("test", UNSET)

        _extra = d.pop("extra", UNSET)
        extra: ReceiveAppSumoBoardsLicensingEventBodyExtra | Unset
        if isinstance(_extra, Unset):
            extra = UNSET
        else:
            extra = ReceiveAppSumoBoardsLicensingEventBodyExtra.from_dict(_extra)

        receive_app_sumo_boards_licensing_event_body = cls(
            license_key=license_key,
            event=event,
            prev_license_key=prev_license_key,
            created_at=created_at,
            event_timestamp=event_timestamp,
            license_status=license_status,
            tier=tier,
            test=test,
            extra=extra,
        )

        receive_app_sumo_boards_licensing_event_body.additional_properties = d
        return receive_app_sumo_boards_licensing_event_body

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
