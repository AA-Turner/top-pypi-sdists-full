from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.start_marketplace_vendor_identity_check_response_200_state import (
    StartMarketplaceVendorIdentityCheckResponse200State,
)

T = TypeVar("T", bound="StartMarketplaceVendorIdentityCheckResponse200")


@_attrs_define
class StartMarketplaceVendorIdentityCheckResponse200:
    """
    Attributes:
        url (None | str):
        state (StartMarketplaceVendorIdentityCheckResponse200State):
    """

    url: None | str
    state: StartMarketplaceVendorIdentityCheckResponse200State
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url: None | str
        url = self.url

        state = self.state.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "state": state,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        url = _parse_url(d.pop("url"))

        state = StartMarketplaceVendorIdentityCheckResponse200State(d.pop("state"))

        start_marketplace_vendor_identity_check_response_200 = cls(
            url=url,
            state=state,
        )

        start_marketplace_vendor_identity_check_response_200.additional_properties = d
        return start_marketplace_vendor_identity_check_response_200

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
