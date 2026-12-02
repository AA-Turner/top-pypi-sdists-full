from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_backup_tier import ComputeBackupTier


T = TypeVar("T", bound="GetComputeServerBackupTierResponse200")


@_attrs_define
class GetComputeServerBackupTierResponse200:
    """
    Attributes:
        data (ComputeBackupTier): A machine's backup tier and the price of moving it.

            ⛔ `tier` is the provider's own word, verbatim (`normal` / `upgraded`), because rounding it to a boolean loses
            the difference between "which tier am I on" and "are backups on". The value a client SENDS is ours (`standard` /
            `pro`) — the provider's vocabulary is not a customer's, and "normal" reads as a judgement about the other
            choice.
    """

    data: ComputeBackupTier

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_backup_tier import ComputeBackupTier  # noqa: PLC0415

        d = dict(src_dict)
        data = ComputeBackupTier.from_dict(d.pop("data"))

        get_compute_server_backup_tier_response_200 = cls(
            data=data,
        )

        return get_compute_server_backup_tier_response_200
