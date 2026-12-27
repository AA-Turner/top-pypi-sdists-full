from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_deploy_hook_call_reason import ContainerDeployHookCallReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="ContainerDeployHookCall")


@_attrs_define
class ContainerDeployHookCall:
    """
    Attributes:
        started (bool):
        reason (ContainerDeployHookCallReason):
        app_id (UUID):
        build_id (UUID | Unset):
        number (int | Unset): The build number.
    """

    started: bool
    reason: ContainerDeployHookCallReason
    app_id: UUID
    build_id: UUID | Unset = UNSET
    number: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        started = self.started

        reason = self.reason.value

        app_id = str(self.app_id)

        build_id: str | Unset = UNSET
        if not isinstance(self.build_id, Unset):
            build_id = str(self.build_id)

        number = self.number

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "started": started,
                "reason": reason,
                "app_id": app_id,
            }
        )
        if build_id is not UNSET:
            field_dict["build_id"] = build_id
        if number is not UNSET:
            field_dict["number"] = number

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        started = d.pop("started")

        reason = ContainerDeployHookCallReason(d.pop("reason"))

        app_id = UUID(d.pop("app_id"))

        _build_id = d.pop("build_id", UNSET)
        build_id: UUID | Unset
        if isinstance(_build_id, Unset):
            build_id = UNSET
        else:
            build_id = UUID(_build_id)

        number = d.pop("number", UNSET)

        container_deploy_hook_call = cls(
            started=started,
            reason=reason,
            app_id=app_id,
            build_id=build_id,
            number=number,
        )

        container_deploy_hook_call.additional_properties = d
        return container_deploy_hook_call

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
