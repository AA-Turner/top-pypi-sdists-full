from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_vps_quote import ComputeVpsQuote


T = TypeVar("T", bound="QuoteVpsConfigurationResponse200")


@_attrs_define
class QuoteVpsConfigurationResponse200:
    """
    Attributes:
        data (ComputeVpsQuote): One configured VPS, itemised. Every figure is integer minor units of `currency`;
            `total_minor` is the sum and is the number to show the customer.
    """

    data: ComputeVpsQuote

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_vps_quote import ComputeVpsQuote  # noqa: PLC0415

        d = dict(src_dict)
        data = ComputeVpsQuote.from_dict(d.pop("data"))

        quote_vps_configuration_response_200 = cls(
            data=data,
        )

        return quote_vps_configuration_response_200
