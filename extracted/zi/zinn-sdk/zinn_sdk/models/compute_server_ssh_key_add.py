from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_ssh_key_add_mode import ComputeServerSshKeyAddMode
from ..models.compute_server_ssh_key_add_reason import ComputeServerSshKeyAddReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeServerSshKeyAdd")


@_attrs_define
class ComputeServerSshKeyAdd:
    """
    Attributes:
        mode (ComputeServerSshKeyAddMode):
        key_id (str):
        public_key (str): The one public line (not a secret).
        command (str): For `manual`, the command to paste on the machine; empty when queued.
        reason (ComputeServerSshKeyAddReason | Unset): Why the answer is `manual`: the web terminal is off, or the
            machine was built before it was turned on so our key is not on it. Empty when queued.
    """

    mode: ComputeServerSshKeyAddMode
    key_id: str
    public_key: str
    command: str
    reason: ComputeServerSshKeyAddReason | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode = self.mode.value

        key_id = self.key_id

        public_key = self.public_key

        command = self.command

        reason: str | Unset = UNSET
        if not isinstance(self.reason, Unset):
            reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "key_id": key_id,
                "public_key": public_key,
                "command": command,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        mode = ComputeServerSshKeyAddMode(d.pop("mode"))

        key_id = d.pop("key_id")

        public_key = d.pop("public_key")

        command = d.pop("command")

        _reason = d.pop("reason", UNSET)
        reason: ComputeServerSshKeyAddReason | Unset
        if isinstance(_reason, Unset):
            reason = UNSET
        else:
            reason = ComputeServerSshKeyAddReason(_reason)

        compute_server_ssh_key_add = cls(
            mode=mode,
            key_id=key_id,
            public_key=public_key,
            command=command,
            reason=reason,
        )

        compute_server_ssh_key_add.additional_properties = d
        return compute_server_ssh_key_add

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
