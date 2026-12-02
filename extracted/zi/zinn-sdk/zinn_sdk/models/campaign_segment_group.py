from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.campaign_segment_group_op import CampaignSegmentGroupOp

if TYPE_CHECKING:
    from ..models.campaign_segment_condition import CampaignSegmentCondition


T = TypeVar("T", bound="CampaignSegmentGroup")


@_attrs_define
class CampaignSegmentGroup:
    """
    Attributes:
        op (CampaignSegmentGroupOp):
        children (list[CampaignSegmentCondition | CampaignSegmentGroup]): ⛔ At least one. An empty group compiles to a
            tautology in every naive implementation, so a half-built segment would silently mean the entire estate.
    """

    op: CampaignSegmentGroupOp
    children: list[CampaignSegmentCondition | CampaignSegmentGroup]

    def to_dict(self) -> dict[str, Any]:
        op = self.op.value

        children = []
        for children_item_data in self.children:
            children_item: dict[str, Any]
            if isinstance(children_item_data, CampaignSegmentGroup):
                children_item = children_item_data.to_dict()
            else:
                children_item = children_item_data.to_dict()

            children.append(children_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "op": op,
                "children": children,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_segment_condition import CampaignSegmentCondition  # noqa: PLC0415

        d = dict(src_dict)
        op = CampaignSegmentGroupOp(d.pop("op"))

        children = []
        _children = d.pop("children")
        for children_item_data in _children:

            def _parse_children_item(data: object) -> CampaignSegmentCondition | CampaignSegmentGroup:
                try:
                    if not isinstance(data, dict):
                        raise TypeError()
                    componentsschemas_campaign_segment_node_type_0 = CampaignSegmentGroup.from_dict(data)

                    return componentsschemas_campaign_segment_node_type_0
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_campaign_segment_node_type_1 = CampaignSegmentCondition.from_dict(data)

                return componentsschemas_campaign_segment_node_type_1

            children_item = _parse_children_item(children_item_data)

            children.append(children_item)

        campaign_segment_group = cls(
            op=op,
            children=children,
        )

        return campaign_segment_group
