from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeTrafficPackOrderRequest")


@_attrs_define
class ComputeTrafficPackOrderRequest:
    """
    Attributes:
        tb (int): Whole TB to buy; no upper limit.
        idempotency_key (str | Unset):
    """

    tb: int
    idempotency_key: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        tb = self.tb

        idempotency_key = self.idempotency_key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tb": tb,
            }
        )
        if idempotency_key is not UNSET:
            field_dict["idempotency_key"] = idempotency_key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        tb = d.pop("tb")

        idempotency_key = d.pop("idempotency_key", UNSET)

        compute_traffic_pack_order_request = cls(
            tb=tb,
            idempotency_key=idempotency_key,
        )

        return compute_traffic_pack_order_request
