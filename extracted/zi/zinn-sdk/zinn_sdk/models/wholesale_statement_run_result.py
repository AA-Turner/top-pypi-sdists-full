from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="WholesaleStatementRunResult")


@_attrs_define
class WholesaleStatementRunResult:
    """
    Attributes:
        statements (list[UUID]):
        line_count (int):
        unpriced_count (int):
    """

    statements: list[UUID]
    line_count: int
    unpriced_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        statements = []
        for statements_item_data in self.statements:
            statements_item = str(statements_item_data)
            statements.append(statements_item)

        line_count = self.line_count

        unpriced_count = self.unpriced_count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "statements": statements,
                "line_count": line_count,
                "unpriced_count": unpriced_count,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        statements = []
        _statements = d.pop("statements")
        for statements_item_data in _statements:
            statements_item = UUID(statements_item_data)

            statements.append(statements_item)

        line_count = d.pop("line_count")

        unpriced_count = d.pop("unpriced_count")

        wholesale_statement_run_result = cls(
            statements=statements,
            line_count=line_count,
            unpriced_count=unpriced_count,
        )

        wholesale_statement_run_result.additional_properties = d
        return wholesale_statement_run_result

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
