from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminGoogleAdsReadiness")


@_attrs_define
class AdminGoogleAdsReadiness:
    """
    Attributes:
        credentials (bool):
        validate_blocker (str):
        live_blocker (str):
    """

    credentials: bool
    validate_blocker: str
    live_blocker: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        credentials = self.credentials

        validate_blocker = self.validate_blocker

        live_blocker = self.live_blocker

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "credentials": credentials,
                "validate_blocker": validate_blocker,
                "live_blocker": live_blocker,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        credentials = d.pop("credentials")

        validate_blocker = d.pop("validate_blocker")

        live_blocker = d.pop("live_blocker")

        admin_google_ads_readiness = cls(
            credentials=credentials,
            validate_blocker=validate_blocker,
            live_blocker=live_blocker,
        )

        admin_google_ads_readiness.additional_properties = d
        return admin_google_ads_readiness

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
