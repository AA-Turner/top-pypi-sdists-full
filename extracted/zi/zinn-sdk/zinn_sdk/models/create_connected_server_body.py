from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.create_connected_server_body_mode import CreateConnectedServerBodyMode
from ..models.create_connected_server_body_os_family import CreateConnectedServerBodyOsFamily
from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateConnectedServerBody")


@_attrs_define
class CreateConnectedServerBody:
    """
    Attributes:
        label (str):
        os_family (CreateConnectedServerBodyOsFamily):
        org_id (UUID | Unset):
        mode (CreateConnectedServerBodyMode | Unset):  Default: CreateConnectedServerBodyMode.WATCH.
    """

    label: str
    os_family: CreateConnectedServerBodyOsFamily
    org_id: UUID | Unset = UNSET
    mode: CreateConnectedServerBodyMode | Unset = CreateConnectedServerBodyMode.WATCH

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        os_family = self.os_family.value

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "label": label,
                "os_family": os_family,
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

        os_family = CreateConnectedServerBodyOsFamily(d.pop("os_family"))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        _mode = d.pop("mode", UNSET)
        mode: CreateConnectedServerBodyMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = CreateConnectedServerBodyMode(_mode)

        create_connected_server_body = cls(
            label=label,
            os_family=os_family,
            org_id=org_id,
            mode=mode,
        )

        return create_connected_server_body
