from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_move_access_entry_kind import AiMoveAccessEntryKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AiMoveAccessEntry")


@_attrs_define
class AiMoveAccessEntry:
    """One way in. `host`/`port`/`kind`/`url` are kept on the request; `username`, `password`, `private_key`, `api_token`
    and `name` go to Vault only and are never returned.

        Attributes:
            kind (AiMoveAccessEntryKind | Unset): panel only
            host (str | Unset):
            url (str | Unset): wp_admin only
            port (int | None | Unset):
            username (str | Unset):
            password (str | Unset):
            private_key (str | Unset):
            api_token (str | Unset):
            name (str | Unset): database only: the database name
    """

    kind: AiMoveAccessEntryKind | Unset = UNSET
    host: str | Unset = UNSET
    url: str | Unset = UNSET
    port: int | None | Unset = UNSET
    username: str | Unset = UNSET
    password: str | Unset = UNSET
    private_key: str | Unset = UNSET
    api_token: str | Unset = UNSET
    name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        host = self.host

        url = self.url

        port: int | None | Unset
        if isinstance(self.port, Unset):
            port = UNSET
        else:
            port = self.port

        username = self.username

        password = self.password

        private_key = self.private_key

        api_token = self.api_token

        name = self.name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if kind is not UNSET:
            field_dict["kind"] = kind
        if host is not UNSET:
            field_dict["host"] = host
        if url is not UNSET:
            field_dict["url"] = url
        if port is not UNSET:
            field_dict["port"] = port
        if username is not UNSET:
            field_dict["username"] = username
        if password is not UNSET:
            field_dict["password"] = password
        if private_key is not UNSET:
            field_dict["private_key"] = private_key
        if api_token is not UNSET:
            field_dict["api_token"] = api_token
        if name is not UNSET:
            field_dict["name"] = name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _kind = d.pop("kind", UNSET)
        kind: AiMoveAccessEntryKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = AiMoveAccessEntryKind(_kind)

        host = d.pop("host", UNSET)

        url = d.pop("url", UNSET)

        def _parse_port(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        port = _parse_port(d.pop("port", UNSET))

        username = d.pop("username", UNSET)

        password = d.pop("password", UNSET)

        private_key = d.pop("private_key", UNSET)

        api_token = d.pop("api_token", UNSET)

        name = d.pop("name", UNSET)

        ai_move_access_entry = cls(
            kind=kind,
            host=host,
            url=url,
            port=port,
            username=username,
            password=password,
            private_key=private_key,
            api_token=api_token,
            name=name,
        )

        ai_move_access_entry.additional_properties = d
        return ai_move_access_entry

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
