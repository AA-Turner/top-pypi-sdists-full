from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_tracking_check_recovery_confirm import AdsTrackingCheckRecoveryConfirm


T = TypeVar("T", bound="AdsTrackingCheckRecovery")


@_attrs_define
class AdsTrackingCheckRecovery:
    """The recovery run's counts. `confirm` is Google's verdict (Data Manager request status, TENANT-DM-STATUS) on requests
    it accepted earlier: `refused` rows Google refused after accepting the request (never an undecided or refunded row),
    `again` the ones of those sent again later (a refused request goes again whole, then split once in two, each try
    waiting longer), `partial` requests Google recorded only in part, `undecided` rows Google gave no verdict on within
    3 days (sent again), `refunded` rows refunded while awaiting and never recorded, `unreadable` requests whose status
    could not be read this run (asked again after a back-off).

        Attributes:
            confirm (AdsTrackingCheckRecoveryConfirm | Unset):
    """

    confirm: AdsTrackingCheckRecoveryConfirm | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        confirm: dict[str, Any] | Unset = UNSET
        if not isinstance(self.confirm, Unset):
            confirm = self.confirm.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if confirm is not UNSET:
            field_dict["confirm"] = confirm

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_check_recovery_confirm import AdsTrackingCheckRecoveryConfirm  # noqa: PLC0415

        d = dict(src_dict)
        _confirm = d.pop("confirm", UNSET)
        confirm: AdsTrackingCheckRecoveryConfirm | Unset
        if isinstance(_confirm, Unset):
            confirm = UNSET
        else:
            confirm = AdsTrackingCheckRecoveryConfirm.from_dict(_confirm)

        ads_tracking_check_recovery = cls(
            confirm=confirm,
        )

        ads_tracking_check_recovery.additional_properties = d
        return ads_tracking_check_recovery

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
