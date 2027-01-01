from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset







T = TypeVar("T", bound="WebhookFactFieldDifference")



@_attrs_define
class WebhookFactFieldDifference:
    """ 
        Attributes:
            field (str): What was compared. Open-ended; today `commit`, `release`, `severity`, `upToDate`, `visibility`,
                `labels`, `title`, `state`, `verdict`, `lastCommentAt`, `updatedAt`, `status`, `conclusion`, `commentIds`,
                `commentCount` and `commentBody`.
            differed (int): How many comparisons of it differed.
     """

    field: str
    differed: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        field = self.field

        differed = self.differed


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "field": field,
            "differed": differed,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        field = d.pop("field")

        differed = d.pop("differed")

        webhook_fact_field_difference = cls(
            field=field,
            differed=differed,
        )


        webhook_fact_field_difference.additional_properties = d
        return webhook_fact_field_difference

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
