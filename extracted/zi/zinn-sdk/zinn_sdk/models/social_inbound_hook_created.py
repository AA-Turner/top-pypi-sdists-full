from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_inbound_hook_created_mode import SocialInboundHookCreatedMode

T = TypeVar("T", bound="SocialInboundHookCreated")


@_attrs_define
class SocialInboundHookCreated:
    """
    Attributes:
        id (UUID):
        label (str):
        token_hint (str):
        mode (SocialInboundHookCreatedMode):
        connection_ids (list[UUID]):
        uses (int):
        last_used_at (datetime.datetime | None):
        created_at (datetime.datetime):
        token (str): The credential (`zsh_...`). Shown once.
        url (str): POST here to create a post.
    """

    id: UUID
    label: str
    token_hint: str
    mode: SocialInboundHookCreatedMode
    connection_ids: list[UUID]
    uses: int
    last_used_at: datetime.datetime | None
    created_at: datetime.datetime
    token: str
    url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        label = self.label

        token_hint = self.token_hint

        mode = self.mode.value

        connection_ids = []
        for connection_ids_item_data in self.connection_ids:
            connection_ids_item = str(connection_ids_item_data)
            connection_ids.append(connection_ids_item)

        uses = self.uses

        last_used_at: None | str
        if isinstance(self.last_used_at, datetime.datetime):
            last_used_at = self.last_used_at.isoformat()
        else:
            last_used_at = self.last_used_at

        created_at = self.created_at.isoformat()

        token = self.token

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "label": label,
                "token_hint": token_hint,
                "mode": mode,
                "connection_ids": connection_ids,
                "uses": uses,
                "last_used_at": last_used_at,
                "created_at": created_at,
                "token": token,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        label = d.pop("label")

        token_hint = d.pop("token_hint")

        mode = SocialInboundHookCreatedMode(d.pop("mode"))

        connection_ids = []
        _connection_ids = d.pop("connection_ids")
        for connection_ids_item_data in _connection_ids:
            connection_ids_item = UUID(connection_ids_item_data)

            connection_ids.append(connection_ids_item)

        uses = d.pop("uses")

        def _parse_last_used_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_used_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_used_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_used_at = _parse_last_used_at(d.pop("last_used_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        token = d.pop("token")

        url = d.pop("url")

        social_inbound_hook_created = cls(
            id=id,
            label=label,
            token_hint=token_hint,
            mode=mode,
            connection_ids=connection_ids,
            uses=uses,
            last_used_at=last_used_at,
            created_at=created_at,
            token=token,
            url=url,
        )

        social_inbound_hook_created.additional_properties = d
        return social_inbound_hook_created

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
