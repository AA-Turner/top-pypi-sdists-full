from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeClusterQuote")


@_attrs_define
class ComputeClusterQuote:
    """
    Attributes:
        nodes (int):
        node_monthly_price_minor (int):
        monthly_price_minor (int): Every machine for a whole month — the most a calendar month can cost.
        currency (str):
        required_minor (int): The balance needed before anything is built.
    """

    nodes: int
    node_monthly_price_minor: int
    monthly_price_minor: int
    currency: str
    required_minor: int

    def to_dict(self) -> dict[str, Any]:
        nodes = self.nodes

        node_monthly_price_minor = self.node_monthly_price_minor

        monthly_price_minor = self.monthly_price_minor

        currency = self.currency

        required_minor = self.required_minor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "nodes": nodes,
                "node_monthly_price_minor": node_monthly_price_minor,
                "monthly_price_minor": monthly_price_minor,
                "currency": currency,
                "required_minor": required_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        nodes = d.pop("nodes")

        node_monthly_price_minor = d.pop("node_monthly_price_minor")

        monthly_price_minor = d.pop("monthly_price_minor")

        currency = d.pop("currency")

        required_minor = d.pop("required_minor")

        compute_cluster_quote = cls(
            nodes=nodes,
            node_monthly_price_minor=node_monthly_price_minor,
            monthly_price_minor=monthly_price_minor,
            currency=currency,
            required_minor=required_minor,
        )

        return compute_cluster_quote
