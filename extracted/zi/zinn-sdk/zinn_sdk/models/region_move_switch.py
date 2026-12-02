from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RegionMoveSwitch")


@_attrs_define
class RegionMoveSwitch:
    """
    Attributes:
        enabled (bool):
        proof_org_ids (list[UUID]):
        changed_by (str):
        changed_at (datetime.datetime | None):
        estimate_median_minutes (int | None): Measured on every save from the fleet's finished moves; never typed.
        estimate_p90_minutes (int | None):
        estimate_sample (int):
        estimate_measured_at (datetime.datetime | None):
    """

    enabled: bool
    proof_org_ids: list[UUID]
    changed_by: str
    changed_at: datetime.datetime | None
    estimate_median_minutes: int | None
    estimate_p90_minutes: int | None
    estimate_sample: int
    estimate_measured_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        proof_org_ids = []
        for proof_org_ids_item_data in self.proof_org_ids:
            proof_org_ids_item = str(proof_org_ids_item_data)
            proof_org_ids.append(proof_org_ids_item)

        changed_by = self.changed_by

        changed_at: None | str
        if isinstance(self.changed_at, datetime.datetime):
            changed_at = self.changed_at.isoformat()
        else:
            changed_at = self.changed_at

        estimate_median_minutes: int | None
        estimate_median_minutes = self.estimate_median_minutes

        estimate_p90_minutes: int | None
        estimate_p90_minutes = self.estimate_p90_minutes

        estimate_sample = self.estimate_sample

        estimate_measured_at: None | str
        if isinstance(self.estimate_measured_at, datetime.datetime):
            estimate_measured_at = self.estimate_measured_at.isoformat()
        else:
            estimate_measured_at = self.estimate_measured_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "proof_org_ids": proof_org_ids,
                "changed_by": changed_by,
                "changed_at": changed_at,
                "estimate_median_minutes": estimate_median_minutes,
                "estimate_p90_minutes": estimate_p90_minutes,
                "estimate_sample": estimate_sample,
                "estimate_measured_at": estimate_measured_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        proof_org_ids = []
        _proof_org_ids = d.pop("proof_org_ids")
        for proof_org_ids_item_data in _proof_org_ids:
            proof_org_ids_item = UUID(proof_org_ids_item_data)

            proof_org_ids.append(proof_org_ids_item)

        changed_by = d.pop("changed_by")

        def _parse_changed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        changed_at = _parse_changed_at(d.pop("changed_at"))

        def _parse_estimate_median_minutes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        estimate_median_minutes = _parse_estimate_median_minutes(d.pop("estimate_median_minutes"))

        def _parse_estimate_p90_minutes(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        estimate_p90_minutes = _parse_estimate_p90_minutes(d.pop("estimate_p90_minutes"))

        estimate_sample = d.pop("estimate_sample")

        def _parse_estimate_measured_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                estimate_measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return estimate_measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        estimate_measured_at = _parse_estimate_measured_at(d.pop("estimate_measured_at"))

        region_move_switch = cls(
            enabled=enabled,
            proof_org_ids=proof_org_ids,
            changed_by=changed_by,
            changed_at=changed_at,
            estimate_median_minutes=estimate_median_minutes,
            estimate_p90_minutes=estimate_p90_minutes,
            estimate_sample=estimate_sample,
            estimate_measured_at=estimate_measured_at,
        )

        region_move_switch.additional_properties = d
        return region_move_switch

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
