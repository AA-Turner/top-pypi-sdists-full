from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.graph_schema_schema import GraphSchemaSchema


T = TypeVar("T", bound="GraphSchema")


@_attrs_define
class GraphSchema:
    """What an agent reads at a session's start to query the graph: the query's
    schema and the ontology, generated for the session's workspace from its
    entities, properties and relations (docs/design/api.md, `/v1/graph`).

        Attributes:
            version (str): A hash of `schema` and `markdown`, also the `ETag`: the same while the definitions are.
            schema (GraphSchemaSchema): A query body, `{ queries }`, as JSON Schema 2020-12: each query's
                `from` (an entity, or node IDs), its `where` operators per type, its
                `select`, `include` and `aggregate` keys, as the server checks them.
            markdown (str): The ontology in Markdown, for an agent's system prompt: how to query it, then each entity, its
                properties and relations.
    """

    version: str
    schema: GraphSchemaSchema
    markdown: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.graph_schema_schema import GraphSchemaSchema  # noqa: PLC0415

        version = self.version

        schema = self.schema.to_dict()

        markdown = self.markdown

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "schema": schema,
                "markdown": markdown,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.graph_schema_schema import GraphSchemaSchema  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version")

        schema = GraphSchemaSchema.from_dict(d.pop("schema"))

        markdown = d.pop("markdown")

        graph_schema = cls(
            version=version,
            schema=schema,
            markdown=markdown,
        )

        graph_schema.additional_properties = d
        return graph_schema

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
