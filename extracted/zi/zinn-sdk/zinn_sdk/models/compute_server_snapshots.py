from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_server_snapshot import ComputeServerSnapshot
    from ..models.compute_server_snapshots_estimate_type_0 import ComputeServerSnapshotsEstimateType0


T = TypeVar("T", bound="ComputeServerSnapshots")


@_attrs_define
class ComputeServerSnapshots:
    """
    Attributes:
        data (list[ComputeServerSnapshot]):
        estimate (ComputeServerSnapshotsEstimateType0 | None | Unset): b: the most ONE new snapshot of this machine can
            cost per month (a snapshot the size of its whole disk), shown in the take-a-snapshot confirm before anything is
            taken. `null` when no figure can be stated right now.
    """

    data: list[ComputeServerSnapshot]
    estimate: ComputeServerSnapshotsEstimateType0 | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_server_snapshots_estimate_type_0 import ComputeServerSnapshotsEstimateType0  # noqa: PLC0415

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        estimate: dict[str, Any] | None | Unset
        if isinstance(self.estimate, Unset):
            estimate = UNSET
        elif isinstance(self.estimate, ComputeServerSnapshotsEstimateType0):
            estimate = self.estimate.to_dict()
        else:
            estimate = self.estimate

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )
        if estimate is not UNSET:
            field_dict["estimate"] = estimate

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_snapshot import ComputeServerSnapshot  # noqa: PLC0415
        from ..models.compute_server_snapshots_estimate_type_0 import ComputeServerSnapshotsEstimateType0  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeServerSnapshot.from_dict(data_item_data)

            data.append(data_item)

        def _parse_estimate(data: object) -> ComputeServerSnapshotsEstimateType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                estimate_type_0 = ComputeServerSnapshotsEstimateType0.from_dict(data)

                return estimate_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeServerSnapshotsEstimateType0 | None | Unset, data)

        estimate = _parse_estimate(d.pop("estimate", UNSET))

        compute_server_snapshots = cls(
            data=data,
            estimate=estimate,
        )

        return compute_server_snapshots
