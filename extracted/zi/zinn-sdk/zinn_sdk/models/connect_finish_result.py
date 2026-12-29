from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectFinishResult")


@_attrs_define
class ConnectFinishResult:
    """
    Attributes:
        outcome (str): `connected` means the connection is made; `failed` means nothing was connected and the customer
            can start again. A service may answer a word of its own, such as `reconnected`, `connectedUnverified` (the test
            message did not arrive), `noAccounts`, `scope` (a permission was left out), `planLimit` or `refused`. Treat a
            word you do not know as `failed`.
        count (int | Unset): How many accounts were connected, for a service that can connect several.
    """

    outcome: str
    count: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome

        count = self.count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "outcome": outcome,
            }
        )
        if count is not UNSET:
            field_dict["count"] = count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        outcome = d.pop("outcome")

        count = d.pop("count", UNSET)

        connect_finish_result = cls(
            outcome=outcome,
            count=count,
        )

        connect_finish_result.additional_properties = d
        return connect_finish_result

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
