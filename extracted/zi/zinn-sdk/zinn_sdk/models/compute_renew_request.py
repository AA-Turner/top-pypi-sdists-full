from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeRenewRequest")


@_attrs_define
class ComputeRenewRequest:
    """How much longer to buy.

    Attributes:
        term_months (int): Months to add to the existing term. Outside 1…36 is refused `422` before the provider is
            called. Example: 12.
    """

    term_months: int

    def to_dict(self) -> dict[str, Any]:
        term_months = self.term_months

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "term_months": term_months,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        term_months = d.pop("term_months")

        compute_renew_request = cls(
            term_months=term_months,
        )

        return compute_renew_request
