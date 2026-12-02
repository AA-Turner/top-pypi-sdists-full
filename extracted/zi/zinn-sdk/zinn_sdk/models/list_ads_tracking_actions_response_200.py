from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.list_ads_tracking_actions_response_200_data_item import ListAdsTrackingActionsResponse200DataItem
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="ListAdsTrackingActionsResponse200")


@_attrs_define
class ListAdsTrackingActionsResponse200:
    """
    Attributes:
        needs_reconnect (bool): No token for this account (never connected or lost) — nothing was read.
        data (list[ListAdsTrackingActionsResponse200DataItem]):
        failure (None | VendorFailure):
    """

    needs_reconnect: bool
    data: list[ListAdsTrackingActionsResponse200DataItem]
    failure: None | VendorFailure
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        needs_reconnect = self.needs_reconnect

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        failure: dict[str, Any] | None
        if isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "needs_reconnect": needs_reconnect,
                "data": data,
                "failure": failure,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_ads_tracking_actions_response_200_data_item import ListAdsTrackingActionsResponse200DataItem  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        needs_reconnect = d.pop("needs_reconnect")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ListAdsTrackingActionsResponse200DataItem.from_dict(data_item_data)

            data.append(data_item)

        def _parse_failure(data: object) -> None | VendorFailure:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_1 = VendorFailure.from_dict(data)

                return failure_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | VendorFailure, data)

        failure = _parse_failure(d.pop("failure"))

        list_ads_tracking_actions_response_200 = cls(
            needs_reconnect=needs_reconnect,
            data=data,
            failure=failure,
        )

        list_ads_tracking_actions_response_200.additional_properties = d
        return list_ads_tracking_actions_response_200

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
