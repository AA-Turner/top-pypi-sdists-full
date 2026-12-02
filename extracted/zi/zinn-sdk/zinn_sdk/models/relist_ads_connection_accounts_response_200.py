from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.relist_ads_connection_accounts_response_200_platform import RelistAdsConnectionAccountsResponse200Platform

T = TypeVar("T", bound="RelistAdsConnectionAccountsResponse200")


@_attrs_define
class RelistAdsConnectionAccountsResponse200:
    """
    Attributes:
        grant_id (None | UUID):
        platform (RelistAdsConnectionAccountsResponse200Platform):
    """

    grant_id: None | UUID
    platform: RelistAdsConnectionAccountsResponse200Platform
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        grant_id: None | str
        if isinstance(self.grant_id, UUID):
            grant_id = str(self.grant_id)
        else:
            grant_id = self.grant_id

        platform = self.platform.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "grant_id": grant_id,
                "platform": platform,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_grant_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                grant_id_type_0 = UUID(data)

                return grant_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        grant_id = _parse_grant_id(d.pop("grant_id"))

        platform = RelistAdsConnectionAccountsResponse200Platform(d.pop("platform"))

        relist_ads_connection_accounts_response_200 = cls(
            grant_id=grant_id,
            platform=platform,
        )

        relist_ads_connection_accounts_response_200.additional_properties = d
        return relist_ads_connection_accounts_response_200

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
