from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.storage_usage_cap_type_0 import StorageUsageCapType0


T = TypeVar("T", bound="StorageUsage")


@_attrs_define
class StorageUsage:
    """
    Attributes:
        measured (bool): Whether these figures are an observation. `false` means no bucket has been measured yet, so
            `bytes_stored` is a default and **must not** be drawn as "using none of your allowance" — an org with no
            buckets, an org whose buckets are empty and an org nobody has measured all report zero bytes, and only the last
            is a fault.
        bytes_stored (int): Bytes across the buckets **we own**. A bucket of the customer's own costs us nothing and is
            deliberately excluded — counting it would charge them twice for storage we never provided.
        allowance_gb (int | None): The plan's `object_storage_gb` grant. `null` means no plan in the org chain sells
            storage at all, which is a different answer from a grant of zero.
        measured_at (datetime.datetime | None | Unset):
        objects_stored (int | Unset):
        bucket_count (int | Unset):
        over_allowance_gb (float | Unset): GB beyond the allowance, or `0` — never negative.
        cap (None | StorageUsageCapType0 | Unset): The hard cap, or `null` when the plan states none (then there is no
            limit beyond the overage price and no cap wording is shown). At the cap new uploads are refused with `422`
            `code: STORAGE_CAP_REACHED`; stored files can still be read and deleted. The figure is the latest COMPLETE
            measurement, so an incomplete reading never engages it. An upgrade lifts it at once.
    """

    measured: bool
    bytes_stored: int
    allowance_gb: int | None
    measured_at: datetime.datetime | None | Unset = UNSET
    objects_stored: int | Unset = UNSET
    bucket_count: int | Unset = UNSET
    over_allowance_gb: float | Unset = UNSET
    cap: None | StorageUsageCapType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.storage_usage_cap_type_0 import StorageUsageCapType0  # noqa: PLC0415

        measured = self.measured

        bytes_stored = self.bytes_stored

        allowance_gb: int | None
        allowance_gb = self.allowance_gb

        measured_at: None | str | Unset
        if isinstance(self.measured_at, Unset):
            measured_at = UNSET
        elif isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        objects_stored = self.objects_stored

        bucket_count = self.bucket_count

        over_allowance_gb = self.over_allowance_gb

        cap: dict[str, Any] | None | Unset
        if isinstance(self.cap, Unset):
            cap = UNSET
        elif isinstance(self.cap, StorageUsageCapType0):
            cap = self.cap.to_dict()
        else:
            cap = self.cap

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "measured": measured,
                "bytes_stored": bytes_stored,
                "allowance_gb": allowance_gb,
            }
        )
        if measured_at is not UNSET:
            field_dict["measured_at"] = measured_at
        if objects_stored is not UNSET:
            field_dict["objects_stored"] = objects_stored
        if bucket_count is not UNSET:
            field_dict["bucket_count"] = bucket_count
        if over_allowance_gb is not UNSET:
            field_dict["over_allowance_gb"] = over_allowance_gb
        if cap is not UNSET:
            field_dict["cap"] = cap

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.storage_usage_cap_type_0 import StorageUsageCapType0  # noqa: PLC0415

        d = dict(src_dict)
        measured = d.pop("measured")

        bytes_stored = d.pop("bytes_stored")

        def _parse_allowance_gb(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        allowance_gb = _parse_allowance_gb(d.pop("allowance_gb"))

        def _parse_measured_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        measured_at = _parse_measured_at(d.pop("measured_at", UNSET))

        objects_stored = d.pop("objects_stored", UNSET)

        bucket_count = d.pop("bucket_count", UNSET)

        over_allowance_gb = d.pop("over_allowance_gb", UNSET)

        def _parse_cap(data: object) -> None | StorageUsageCapType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                cap_type_0 = StorageUsageCapType0.from_dict(data)

                return cap_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | StorageUsageCapType0 | Unset, data)

        cap = _parse_cap(d.pop("cap", UNSET))

        storage_usage = cls(
            measured=measured,
            bytes_stored=bytes_stored,
            allowance_gb=allowance_gb,
            measured_at=measured_at,
            objects_stored=objects_stored,
            bucket_count=bucket_count,
            over_allowance_gb=over_allowance_gb,
            cap=cap,
        )

        storage_usage.additional_properties = d
        return storage_usage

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
