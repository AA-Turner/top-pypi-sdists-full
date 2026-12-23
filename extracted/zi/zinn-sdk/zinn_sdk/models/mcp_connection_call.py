from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="McpConnectionCall")


@_attrs_define
class McpConnectionCall:
    """One tool call an MCP key made (from the audit log).

    Attributes:
        id (UUID):
        ts (datetime.datetime):
        tool (str): The tool the key called.
        outcome (str): What happened. `ran` = the tool ran; any other value names why it did not (for example `dry_run`,
            `sandboxed`, `confirm_required`, `spend_blocked`, `refused`, `error`).
        cost_minor (int | None): What the call cost in minor units (a `dry_run` row shows what it WOULD have cost).
            `null` when not recorded.
        currency (None | str): ISO 4217 code for `cost_minor`.
    """

    id: UUID
    ts: datetime.datetime
    tool: str
    outcome: str
    cost_minor: int | None
    currency: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        ts = self.ts.isoformat()

        tool = self.tool

        outcome = self.outcome

        cost_minor: int | None
        cost_minor = self.cost_minor

        currency: None | str
        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "ts": ts,
                "tool": tool,
                "outcome": outcome,
                "cost_minor": cost_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        ts = datetime.datetime.fromisoformat(d.pop("ts"))

        tool = d.pop("tool")

        outcome = d.pop("outcome")

        def _parse_cost_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cost_minor = _parse_cost_minor(d.pop("cost_minor"))

        def _parse_currency(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        currency = _parse_currency(d.pop("currency"))

        mcp_connection_call = cls(
            id=id,
            ts=ts,
            tool=tool,
            outcome=outcome,
            cost_minor=cost_minor,
            currency=currency,
        )

        mcp_connection_call.additional_properties = d
        return mcp_connection_call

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
