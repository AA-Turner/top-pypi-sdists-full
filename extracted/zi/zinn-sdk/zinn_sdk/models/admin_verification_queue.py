from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_verification_queue_row import AdminVerificationQueueRow
    from ..models.marketplace_choice import MarketplaceChoice
    from ..models.page_meta import PageMeta


T = TypeVar("T", bound="AdminVerificationQueue")


@_attrs_define
class AdminVerificationQueue:
    """
    Attributes:
        data (list[AdminVerificationQueueRow]):
        page (PageMeta):
        states (list[MarketplaceChoice]): The selectable filters, served rather than hardcoded in the console.
    """

    data: list[AdminVerificationQueueRow]
    page: PageMeta
    states: list[MarketplaceChoice]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        states = []
        for states_item_data in self.states:
            states_item = states_item_data.to_dict()
            states.append(states_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
                "states": states,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_verification_queue_row import AdminVerificationQueueRow  # noqa: PLC0415
        from ..models.marketplace_choice import MarketplaceChoice  # noqa: PLC0415
        from ..models.page_meta import PageMeta  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdminVerificationQueueRow.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        states = []
        _states = d.pop("states")
        for states_item_data in _states:
            states_item = MarketplaceChoice.from_dict(states_item_data)

            states.append(states_item)

        admin_verification_queue = cls(
            data=data,
            page=page,
            states=states,
        )

        admin_verification_queue.additional_properties = d
        return admin_verification_queue

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
