from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.syndication_connection_create_credentials import SyndicationConnectionCreateCredentials


T = TypeVar("T", bound="SyndicationConnectionCreate")


@_attrs_define
class SyndicationConnectionCreate:
    """
    Attributes:
        channel (str):
        name (str):
        credentials (SyndicationConnectionCreateCredentials): Every value the channel's `fields` name. The secret half
            goes to Vault and is never returned.
        byo (bool | Unset):  Default: False.
    """

    channel: str
    name: str
    credentials: SyndicationConnectionCreateCredentials
    byo: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        channel = self.channel

        name = self.name

        credentials = self.credentials.to_dict()

        byo = self.byo

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "channel": channel,
                "name": name,
                "credentials": credentials,
            }
        )
        if byo is not UNSET:
            field_dict["byo"] = byo

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.syndication_connection_create_credentials import SyndicationConnectionCreateCredentials  # noqa: PLC0415

        d = dict(src_dict)
        channel = d.pop("channel")

        name = d.pop("name")

        credentials = SyndicationConnectionCreateCredentials.from_dict(d.pop("credentials"))

        byo = d.pop("byo", UNSET)

        syndication_connection_create = cls(
            channel=channel,
            name=name,
            credentials=credentials,
            byo=byo,
        )

        syndication_connection_create.additional_properties = d
        return syndication_connection_create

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
