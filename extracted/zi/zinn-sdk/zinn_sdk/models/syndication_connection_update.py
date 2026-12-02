from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.syndication_connection_update_credentials import SyndicationConnectionUpdateCredentials


T = TypeVar("T", bound="SyndicationConnectionUpdate")


@_attrs_define
class SyndicationConnectionUpdate:
    """
    Attributes:
        name (str | Unset):
        credentials (SyndicationConnectionUpdateCredentials | Unset): ⛔ Omit to KEEP the stored credential. Sending it
            replaces the secret half.
    """

    name: str | Unset = UNSET
    credentials: SyndicationConnectionUpdateCredentials | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        credentials: dict[str, Any] | Unset = UNSET
        if not isinstance(self.credentials, Unset):
            credentials = self.credentials.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if credentials is not UNSET:
            field_dict["credentials"] = credentials

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.syndication_connection_update_credentials import SyndicationConnectionUpdateCredentials  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        _credentials = d.pop("credentials", UNSET)
        credentials: SyndicationConnectionUpdateCredentials | Unset
        if isinstance(_credentials, Unset):
            credentials = UNSET
        else:
            credentials = SyndicationConnectionUpdateCredentials.from_dict(_credentials)

        syndication_connection_update = cls(
            name=name,
            credentials=credentials,
        )

        syndication_connection_update.additional_properties = d
        return syndication_connection_update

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
