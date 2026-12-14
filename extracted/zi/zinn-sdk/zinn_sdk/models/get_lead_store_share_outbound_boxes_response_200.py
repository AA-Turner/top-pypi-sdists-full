from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.get_lead_store_share_outbound_boxes_response_200_boxes_item import (
        GetLeadStoreShareOutboundBoxesResponse200BoxesItem,
    )


T = TypeVar("T", bound="GetLeadStoreShareOutboundBoxesResponse200")


@_attrs_define
class GetLeadStoreShareOutboundBoxesResponse200:
    """
    Attributes:
        day (datetime.date):
        at (datetime.datetime):
        project (str):
        boxes (list[GetLeadStoreShareOutboundBoxesResponse200BoxesItem]):
    """

    day: datetime.date
    at: datetime.datetime
    project: str
    boxes: list[GetLeadStoreShareOutboundBoxesResponse200BoxesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        at = self.at.isoformat()

        project = self.project

        boxes = []
        for boxes_item_data in self.boxes:
            boxes_item = boxes_item_data.to_dict()
            boxes.append(boxes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "at": at,
                "project": project,
                "boxes": boxes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_lead_store_share_outbound_boxes_response_200_boxes_item import (
            GetLeadStoreShareOutboundBoxesResponse200BoxesItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        at = datetime.datetime.fromisoformat(d.pop("at"))

        project = d.pop("project")

        boxes = []
        _boxes = d.pop("boxes")
        for boxes_item_data in _boxes:
            boxes_item = GetLeadStoreShareOutboundBoxesResponse200BoxesItem.from_dict(boxes_item_data)

            boxes.append(boxes_item)

        get_lead_store_share_outbound_boxes_response_200 = cls(
            day=day,
            at=at,
            project=project,
            boxes=boxes,
        )

        get_lead_store_share_outbound_boxes_response_200.additional_properties = d
        return get_lead_store_share_outbound_boxes_response_200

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
