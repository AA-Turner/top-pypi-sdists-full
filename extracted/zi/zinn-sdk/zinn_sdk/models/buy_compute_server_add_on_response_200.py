from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.buy_compute_server_add_on_response_200_data_type_0 import BuyComputeServerAddOnResponse200DataType0


T = TypeVar("T", bound="BuyComputeServerAddOnResponse200")


@_attrs_define
class BuyComputeServerAddOnResponse200:
    """
    Attributes:
        data (BuyComputeServerAddOnResponse200DataType0 | None):
    """

    data: BuyComputeServerAddOnResponse200DataType0 | None

    def to_dict(self) -> dict[str, Any]:
        from ..models.buy_compute_server_add_on_response_200_data_type_0 import (
            BuyComputeServerAddOnResponse200DataType0,  # noqa: PLC0415
        )

        data: dict[str, Any] | None
        if isinstance(self.data, BuyComputeServerAddOnResponse200DataType0):
            data = self.data.to_dict()
        else:
            data = self.data

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.buy_compute_server_add_on_response_200_data_type_0 import (
            BuyComputeServerAddOnResponse200DataType0,  # noqa: PLC0415
        )

        d = dict(src_dict)

        def _parse_data(data: object) -> BuyComputeServerAddOnResponse200DataType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                data_type_0 = BuyComputeServerAddOnResponse200DataType0.from_dict(data)

                return data_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(BuyComputeServerAddOnResponse200DataType0 | None, data)

        data = _parse_data(d.pop("data"))

        buy_compute_server_add_on_response_200 = cls(
            data=data,
        )

        return buy_compute_server_add_on_response_200
