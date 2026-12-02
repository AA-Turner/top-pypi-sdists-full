from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeServerCreateSnapshotRequest")


@_attrs_define
class ComputeServerCreateSnapshotRequest:
    """
    Attributes:
        description (str): What to call it. Required and non-blank: an unnamed snapshot renders as a bare provider id,
            and a list of bare ids is one a customer cannot choose a restore point from.
    """

    description: str

    def to_dict(self) -> dict[str, Any]:
        description = self.description

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "description": description,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        description = d.pop("description")

        compute_server_create_snapshot_request = cls(
            description=description,
        )

        return compute_server_create_snapshot_request
