from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="VectorUsage")


@_attrs_define
class VectorUsage:
    """
    Attributes:
        included (bool): Whether the organisation's plan includes the managed vector database. When `false` the meters
            read zero and creating an index is refused; offer the plan that includes it.
        indexes_used (int):
        storage_bytes_used (int):
        queries_this_month (int):
        period (str): The calendar month these query counts are for, as `YYYY-MM` in UTC.
        indexes_limit (int | None | Unset): `null` when the plan states no cap.
        storage_gb_limit (int | None | Unset):
        queries_monthly_limit (int | None | Unset):
    """

    included: bool
    indexes_used: int
    storage_bytes_used: int
    queries_this_month: int
    period: str
    indexes_limit: int | None | Unset = UNSET
    storage_gb_limit: int | None | Unset = UNSET
    queries_monthly_limit: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        included = self.included

        indexes_used = self.indexes_used

        storage_bytes_used = self.storage_bytes_used

        queries_this_month = self.queries_this_month

        period = self.period

        indexes_limit: int | None | Unset
        if isinstance(self.indexes_limit, Unset):
            indexes_limit = UNSET
        else:
            indexes_limit = self.indexes_limit

        storage_gb_limit: int | None | Unset
        if isinstance(self.storage_gb_limit, Unset):
            storage_gb_limit = UNSET
        else:
            storage_gb_limit = self.storage_gb_limit

        queries_monthly_limit: int | None | Unset
        if isinstance(self.queries_monthly_limit, Unset):
            queries_monthly_limit = UNSET
        else:
            queries_monthly_limit = self.queries_monthly_limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "included": included,
                "indexes_used": indexes_used,
                "storage_bytes_used": storage_bytes_used,
                "queries_this_month": queries_this_month,
                "period": period,
            }
        )
        if indexes_limit is not UNSET:
            field_dict["indexes_limit"] = indexes_limit
        if storage_gb_limit is not UNSET:
            field_dict["storage_gb_limit"] = storage_gb_limit
        if queries_monthly_limit is not UNSET:
            field_dict["queries_monthly_limit"] = queries_monthly_limit

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        included = d.pop("included")

        indexes_used = d.pop("indexes_used")

        storage_bytes_used = d.pop("storage_bytes_used")

        queries_this_month = d.pop("queries_this_month")

        period = d.pop("period")

        def _parse_indexes_limit(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        indexes_limit = _parse_indexes_limit(d.pop("indexes_limit", UNSET))

        def _parse_storage_gb_limit(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        storage_gb_limit = _parse_storage_gb_limit(d.pop("storage_gb_limit", UNSET))

        def _parse_queries_monthly_limit(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        queries_monthly_limit = _parse_queries_monthly_limit(d.pop("queries_monthly_limit", UNSET))

        vector_usage = cls(
            included=included,
            indexes_used=indexes_used,
            storage_bytes_used=storage_bytes_used,
            queries_this_month=queries_this_month,
            period=period,
            indexes_limit=indexes_limit,
            storage_gb_limit=storage_gb_limit,
            queries_monthly_limit=queries_monthly_limit,
        )

        vector_usage.additional_properties = d
        return vector_usage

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
