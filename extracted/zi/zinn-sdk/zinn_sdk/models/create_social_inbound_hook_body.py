from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.create_social_inbound_hook_body_mode import CreateSocialInboundHookBodyMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateSocialInboundHookBody")


@_attrs_define
class CreateSocialInboundHookBody:
    """
    Attributes:
        label (str):
        connection_ids (list[UUID]):
        org_id (UUID | Unset):
        mode (CreateSocialInboundHookBodyMode | Unset):  Default: CreateSocialInboundHookBodyMode.DRAFT.
    """

    label: str
    connection_ids: list[UUID]
    org_id: UUID | Unset = UNSET
    mode: CreateSocialInboundHookBodyMode | Unset = CreateSocialInboundHookBodyMode.DRAFT
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        connection_ids = []
        for connection_ids_item_data in self.connection_ids:
            connection_ids_item = str(connection_ids_item_data)
            connection_ids.append(connection_ids_item)

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label": label,
                "connection_ids": connection_ids,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if mode is not UNSET:
            field_dict["mode"] = mode

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        label = d.pop("label")

        connection_ids = []
        _connection_ids = d.pop("connection_ids")
        for connection_ids_item_data in _connection_ids:
            connection_ids_item = UUID(connection_ids_item_data)

            connection_ids.append(connection_ids_item)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        _mode = d.pop("mode", UNSET)
        mode: CreateSocialInboundHookBodyMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = CreateSocialInboundHookBodyMode(_mode)

        create_social_inbound_hook_body = cls(
            label=label,
            connection_ids=connection_ids,
            org_id=org_id,
            mode=mode,
        )

        create_social_inbound_hook_body.additional_properties = d
        return create_social_inbound_hook_body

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
