from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoClientDeleteInput")


@_attrs_define
class SeoClientDeleteInput:
    """
    Attributes:
        confirm_name (str): The client's name, typed exactly.
        confirm_paid (bool | Unset): Required (true) when any month is marked paid; its payment records are deleted too.
    """

    confirm_name: str
    confirm_paid: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        confirm_name = self.confirm_name

        confirm_paid = self.confirm_paid

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "confirm_name": confirm_name,
            }
        )
        if confirm_paid is not UNSET:
            field_dict["confirm_paid"] = confirm_paid

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        confirm_name = d.pop("confirm_name")

        confirm_paid = d.pop("confirm_paid", UNSET)

        seo_client_delete_input = cls(
            confirm_name=confirm_name,
            confirm_paid=confirm_paid,
        )

        return seo_client_delete_input
