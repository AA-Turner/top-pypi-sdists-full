from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ResellerLineWrite")


@_attrs_define
class ResellerLineWrite:
    """
    Attributes:
        disabled (list[str]): The complete set of product-line codes to turn OFF. Anything absent is on. A replacing set
            rather than a patch, so the last save is the truth.
    """

    disabled: list[str]

    def to_dict(self) -> dict[str, Any]:
        disabled = self.disabled

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "disabled": disabled,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        disabled = cast(list[str], d.pop("disabled"))

        reseller_line_write = cls(
            disabled=disabled,
        )

        return reseller_line_write
