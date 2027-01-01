from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.graph_result_aggregate import GraphResultAggregate
    from ..models.graph_result_data_item import GraphResultDataItem


T = TypeVar("T", bound="GraphResult")


@_attrs_define
class GraphResult:
    """A query's answer, or its `error` alone (a node `under` names that the
    workspace lacks, a cursor it never gave, a query that took over 3 s):
    one query's error never hides another's answer.

        Attributes:
            data (list[GraphResultDataItem] | Unset): Its nodes, newest first: each `id`, `entity`, `name`, the values
                selected, its includes' pages.
            aggregate (GraphResultAggregate | Unset): Its aggregates over every node it matched, money per currency.
            next_cursor (str | Unset): Where its next page starts: give it as the query's `cursor`.
            hint (str | Unset): How to narrow it, when its answer was cut.
            error (str | Unset): Why it has no answer.
    """

    data: list[GraphResultDataItem] | Unset = UNSET
    aggregate: GraphResultAggregate | Unset = UNSET
    next_cursor: str | Unset = UNSET
    hint: str | Unset = UNSET
    error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.graph_result_aggregate import GraphResultAggregate  # noqa: PLC0415
        from ..models.graph_result_data_item import GraphResultDataItem  # noqa: PLC0415

        data: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.data, Unset):
            data = []
            for data_item_data in self.data:
                data_item = data_item_data.to_dict()
                data.append(data_item)

        aggregate: dict[str, Any] | Unset = UNSET
        if not isinstance(self.aggregate, Unset):
            aggregate = self.aggregate.to_dict()

        next_cursor = self.next_cursor

        hint = self.hint

        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if data is not UNSET:
            field_dict["data"] = data
        if aggregate is not UNSET:
            field_dict["aggregate"] = aggregate
        if next_cursor is not UNSET:
            field_dict["nextCursor"] = next_cursor
        if hint is not UNSET:
            field_dict["hint"] = hint
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.graph_result_aggregate import GraphResultAggregate  # noqa: PLC0415
        from ..models.graph_result_data_item import GraphResultDataItem  # noqa: PLC0415

        d = dict(src_dict)
        _data = d.pop("data", UNSET)
        data: list[GraphResultDataItem] | Unset = UNSET
        if _data is not UNSET:
            data = []
            for data_item_data in _data:
                data_item = GraphResultDataItem.from_dict(data_item_data)

                data.append(data_item)

        _aggregate = d.pop("aggregate", UNSET)
        aggregate: GraphResultAggregate | Unset
        if isinstance(_aggregate, Unset):
            aggregate = UNSET
        else:
            aggregate = GraphResultAggregate.from_dict(_aggregate)

        next_cursor = d.pop("nextCursor", UNSET)

        hint = d.pop("hint", UNSET)

        error = d.pop("error", UNSET)

        graph_result = cls(
            data=data,
            aggregate=aggregate,
            next_cursor=next_cursor,
            hint=hint,
            error=error,
        )

        graph_result.additional_properties = d
        return graph_result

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
