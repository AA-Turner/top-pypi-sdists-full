from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.redeem_connect_panel_line_response_200_data import RedeemConnectPanelLineResponse200Data


T = TypeVar("T", bound="RedeemConnectPanelLineResponse200")


@_attrs_define
class RedeemConnectPanelLineResponse200:
    """
    Attributes:
        data (RedeemConnectPanelLineResponse200Data):
    """

    data: RedeemConnectPanelLineResponse200Data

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
        from ..models.redeem_connect_panel_line_response_200_data import RedeemConnectPanelLineResponse200Data  # noqa: PLC0415

        d = dict(src_dict)
        data = RedeemConnectPanelLineResponse200Data.from_dict(d.pop("data"))

        redeem_connect_panel_line_response_200 = cls(
            data=data,
        )

        return redeem_connect_panel_line_response_200
