from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerRenameRequest")


@_attrs_define
class ComputeServerRenameRequest:
    """
    Attributes:
        name (str): The machine's new display name. 37 characters is the provider's own limit, mirrored here so the
            refusal comes from this form rather than from the supplier.
    """

    name: str

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        compute_server_rename_request = cls(
            name=name,
        )

        return compute_server_rename_request
