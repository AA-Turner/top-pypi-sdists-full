from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="StorePeopleBatchSoftOptIn")


@_attrs_define
class StorePeopleBatchSoftOptIn:
    """Present only when the store switched the e-mail soft opt-in on. The opt-out it gave at collection, in full (at least
    20 characters), kept as evidence.

        Attributes:
            opt_out_statement (str):
    """

    opt_out_statement: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        opt_out_statement = self.opt_out_statement

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "opt_out_statement": opt_out_statement,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        opt_out_statement = d.pop("opt_out_statement")

        store_people_batch_soft_opt_in = cls(
            opt_out_statement=opt_out_statement,
        )

        store_people_batch_soft_opt_in.additional_properties = d
        return store_people_batch_soft_opt_in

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
