from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerSshKeyAddRequest")


@_attrs_define
class ComputeServerSshKeyAddRequest:
    """
    Attributes:
        key_id (str): The saved key's id, as `listComputeSshKeys` reported it.
    """

    key_id: str

    def to_dict(self) -> dict[str, Any]:
        key_id = self.key_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key_id": key_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key_id = d.pop("key_id")

        compute_server_ssh_key_add_request = cls(
            key_id=key_id,
        )

        return compute_server_ssh_key_add_request
