from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.panel_client import PanelClient


T = TypeVar("T", bound="ListPanelClientsResponse200")


@_attrs_define
class ListPanelClientsResponse200:
    """
    Attributes:
        data (list[PanelClient]):
    """

    data: list[PanelClient]

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.panel_client import PanelClient  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = PanelClient.from_dict(data_item_data)

            data.append(data_item)

        list_panel_clients_response_200 = cls(
            data=data,
        )

        return list_panel_clients_response_200
