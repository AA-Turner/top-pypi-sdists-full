from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_desk_client_detail_latest_ranks_type_0_rows_item_engine import (
    SeoDeskClientDetailLatestRanksType0RowsItemEngine,
)

T = TypeVar("T", bound="SeoDeskClientDetailLatestRanksType0RowsItem")


@_attrs_define
class SeoDeskClientDetailLatestRanksType0RowsItem:
    """
    Attributes:
        phrase (str):
        engine (SeoDeskClientDetailLatestRanksType0RowsItemEngine):
        position (int | None):
        pending (bool):
    """

    phrase: str
    engine: SeoDeskClientDetailLatestRanksType0RowsItemEngine
    position: int | None
    pending: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        phrase = self.phrase

        engine = self.engine.value

        position: int | None
        position = self.position

        pending = self.pending

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "phrase": phrase,
                "engine": engine,
                "position": position,
                "pending": pending,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        phrase = d.pop("phrase")

        engine = SeoDeskClientDetailLatestRanksType0RowsItemEngine(d.pop("engine"))

        def _parse_position(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        position = _parse_position(d.pop("position"))

        pending = d.pop("pending")

        seo_desk_client_detail_latest_ranks_type_0_rows_item = cls(
            phrase=phrase,
            engine=engine,
            position=position,
            pending=pending,
        )

        seo_desk_client_detail_latest_ranks_type_0_rows_item.additional_properties = d
        return seo_desk_client_detail_latest_ranks_type_0_rows_item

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
