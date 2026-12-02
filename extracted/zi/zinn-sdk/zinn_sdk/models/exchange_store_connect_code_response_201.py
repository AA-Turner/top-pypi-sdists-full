from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.store_connect_status import StoreConnectStatus


T = TypeVar("T", bound="ExchangeStoreConnectCodeResponse201")


@_attrs_define
class ExchangeStoreConnectCodeResponse201:
    """
    Attributes:
        token (str): zou_… — store it; it is never shown again.
        connection (StoreConnectStatus):
    """

    token: str
    connection: StoreConnectStatus
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        token = self.token

        connection = self.connection.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "token": token,
                "connection": connection,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.store_connect_status import StoreConnectStatus  # noqa: PLC0415

        d = dict(src_dict)
        token = d.pop("token")

        connection = StoreConnectStatus.from_dict(d.pop("connection"))

        exchange_store_connect_code_response_201 = cls(
            token=token,
            connection=connection,
        )

        exchange_store_connect_code_response_201.additional_properties = d
        return exchange_store_connect_code_response_201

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
