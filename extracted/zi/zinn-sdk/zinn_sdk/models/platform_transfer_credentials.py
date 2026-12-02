from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.platform_transfer_credentials_side import PlatformTransferCredentialsSide

if TYPE_CHECKING:
    from ..models.platform_transfer_credentials_credentials import PlatformTransferCredentialsCredentials


T = TypeVar("T", bound="PlatformTransferCredentials")


@_attrs_define
class PlatformTransferCredentials:
    """
    Attributes:
        side (PlatformTransferCredentialsSide):
        access_method (str):
        url (str):
        credentials (PlatformTransferCredentialsCredentials):
    """

    side: PlatformTransferCredentialsSide
    access_method: str
    url: str
    credentials: PlatformTransferCredentialsCredentials
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        side = self.side.value

        access_method = self.access_method

        url = self.url

        credentials = self.credentials.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "side": side,
                "access_method": access_method,
                "url": url,
                "credentials": credentials,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.platform_transfer_credentials_credentials import PlatformTransferCredentialsCredentials  # noqa: PLC0415

        d = dict(src_dict)
        side = PlatformTransferCredentialsSide(d.pop("side"))

        access_method = d.pop("access_method")

        url = d.pop("url")

        credentials = PlatformTransferCredentialsCredentials.from_dict(d.pop("credentials"))

        platform_transfer_credentials = cls(
            side=side,
            access_method=access_method,
            url=url,
            credentials=credentials,
        )

        platform_transfer_credentials.additional_properties = d
        return platform_transfer_credentials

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
