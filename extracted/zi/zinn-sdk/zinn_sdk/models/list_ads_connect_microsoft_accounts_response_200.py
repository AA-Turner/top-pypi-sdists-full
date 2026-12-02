from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_grant_account import AdsGrantAccount
    from ..models.vendor_failure import VendorFailure


T = TypeVar("T", bound="ListAdsConnectMicrosoftAccountsResponse200")


@_attrs_define
class ListAdsConnectMicrosoftAccountsResponse200:
    """
    Attributes:
        data (list[AdsGrantAccount]):
        failure (None | Unset | VendorFailure): Why the list is empty when the vendor REFUSED it (the §2.57 class, never
            the raw vendor text) — e.g. Microsoft's `IdentityTypeMismatch` (the Ads user signs in with Google). `null` when
            the vendor answered.
    """

    data: list[AdsGrantAccount]
    failure: None | Unset | VendorFailure = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        failure: dict[str, Any] | None | Unset
        if isinstance(self.failure, Unset):
            failure = UNSET
        elif isinstance(self.failure, VendorFailure):
            failure = self.failure.to_dict()
        else:
            failure = self.failure

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )
        if failure is not UNSET:
            field_dict["failure"] = failure

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_grant_account import AdsGrantAccount  # noqa: PLC0415
        from ..models.vendor_failure import VendorFailure  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsGrantAccount.from_dict(data_item_data)

            data.append(data_item)

        def _parse_failure(data: object) -> None | Unset | VendorFailure:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                failure_type_1 = VendorFailure.from_dict(data)

                return failure_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | VendorFailure, data)

        failure = _parse_failure(d.pop("failure", UNSET))

        list_ads_connect_microsoft_accounts_response_200 = cls(
            data=data,
            failure=failure,
        )

        list_ads_connect_microsoft_accounts_response_200.additional_properties = d
        return list_ads_connect_microsoft_accounts_response_200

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
