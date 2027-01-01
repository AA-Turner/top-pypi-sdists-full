from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.graph_request_queries_item import GraphRequestQueriesItem


T = TypeVar("T", bound="GraphRequest")


@_attrs_define
class GraphRequest:
    """Queries of the graph, each checked against the workspace's grammar
    (`GET /v1/graph/schema`'s `schema`): where it starts (`from`: an entity,
    optionally `under` a node, or node IDs), `where`, `select`, `include`,
    `aggregate`, `limit` and `cursor`.

        Attributes:
            queries (list[GraphRequestQueriesItem]):
    """

    queries: list[GraphRequestQueriesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.graph_request_queries_item import GraphRequestQueriesItem  # noqa: PLC0415

        queries = []
        for queries_item_data in self.queries:
            queries_item = queries_item_data.to_dict()
            queries.append(queries_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "queries": queries,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.graph_request_queries_item import GraphRequestQueriesItem  # noqa: PLC0415

        d = dict(src_dict)
        queries = []
        _queries = d.pop("queries")
        for queries_item_data in _queries:
            queries_item = GraphRequestQueriesItem.from_dict(queries_item_data)

            queries.append(queries_item)

        graph_request = cls(
            queries=queries,
        )

        graph_request.additional_properties = d
        return graph_request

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
