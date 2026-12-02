from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeTrafficPackQuoteRequest")


@_attrs_define
class ComputeTrafficPackQuoteRequest:
    """
    Attributes:
        tb (int): Whole TB to buy; no upper limit.
    """

    tb: int

    def to_dict(self) -> dict[str, Any]:
        tb = self.tb

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tb": tb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tb = d.pop("tb")

        compute_traffic_pack_quote_request = cls(
            tb=tb,
        )

        return compute_traffic_pack_quote_request
