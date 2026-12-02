from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_server_snapshot import ComputeServerSnapshot


T = TypeVar("T", bound="ComputeServerSnapshots")


@_attrs_define
class ComputeServerSnapshots:
    """
    Attributes:
        data (list[ComputeServerSnapshot]):
    """

    data: list[ComputeServerSnapshot]

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_snapshot import ComputeServerSnapshot  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeServerSnapshot.from_dict(data_item_data)

            data.append(data_item)

        compute_server_snapshots = cls(
            data=data,
        )

        return compute_server_snapshots
