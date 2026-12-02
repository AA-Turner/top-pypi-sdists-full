from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceValuationRowsAdjustmentsItem")


@_attrs_define
class MarketplaceValuationRowsAdjustmentsItem:
    """
    Attributes:
        id (UUID | Unset):
        factor (str | Unset):
        bucket (str | Unset):
        delta_bps (int | Unset):
        source (str | Unset):
        effective_from (datetime.date | Unset):
        in_force (bool | Unset):
        created_by (str | Unset):
    """

    id: UUID | Unset = UNSET
    factor: str | Unset = UNSET
    bucket: str | Unset = UNSET
    delta_bps: int | Unset = UNSET
    source: str | Unset = UNSET
    effective_from: datetime.date | Unset = UNSET
    in_force: bool | Unset = UNSET
    created_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        factor = self.factor

        bucket = self.bucket

        delta_bps = self.delta_bps

        source = self.source

        effective_from: str | Unset = UNSET
        if not isinstance(self.effective_from, Unset):
            effective_from = self.effective_from.isoformat()

        in_force = self.in_force

        created_by = self.created_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if factor is not UNSET:
            field_dict["factor"] = factor
        if bucket is not UNSET:
            field_dict["bucket"] = bucket
        if delta_bps is not UNSET:
            field_dict["delta_bps"] = delta_bps
        if source is not UNSET:
            field_dict["source"] = source
        if effective_from is not UNSET:
            field_dict["effective_from"] = effective_from
        if in_force is not UNSET:
            field_dict["in_force"] = in_force
        if created_by is not UNSET:
            field_dict["created_by"] = created_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        factor = d.pop("factor", UNSET)

        bucket = d.pop("bucket", UNSET)

        delta_bps = d.pop("delta_bps", UNSET)

        source = d.pop("source", UNSET)

        _effective_from = d.pop("effective_from", UNSET)
        effective_from: datetime.date | Unset
        if isinstance(_effective_from, Unset):
            effective_from = UNSET
        else:
            effective_from = datetime.date.fromisoformat(_effective_from)

        in_force = d.pop("in_force", UNSET)

        created_by = d.pop("created_by", UNSET)

        marketplace_valuation_rows_adjustments_item = cls(
            id=id,
            factor=factor,
            bucket=bucket,
            delta_bps=delta_bps,
            source=source,
            effective_from=effective_from,
            in_force=in_force,
            created_by=created_by,
        )

        marketplace_valuation_rows_adjustments_item.additional_properties = d
        return marketplace_valuation_rows_adjustments_item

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
