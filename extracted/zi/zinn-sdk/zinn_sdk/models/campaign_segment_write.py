from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_segment_condition import CampaignSegmentCondition
    from ..models.campaign_segment_group import CampaignSegmentGroup


T = TypeVar("T", bound="CampaignSegmentWrite")


@_attrs_define
class CampaignSegmentWrite:
    """⛔ No `scope`. It is derived from the caller — staff get the platform scope, a reseller gets their own — and it is
    immutable after creation.

        Attributes:
            name (str):
            definition (CampaignSegmentCondition | CampaignSegmentGroup): A filter tree. Two node shapes and no third: a
                GROUP (`op` with `children`) or a CONDITION (`field`/`operator`/`value`). `not` takes exactly one child — an
                n-ary `not` reads as "none of these" to one author and "not all of these" to the next, and the difference is a
                campaign sent to the wrong people.
            description (str | Unset):
    """

    name: str
    definition: CampaignSegmentCondition | CampaignSegmentGroup
    description: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.campaign_segment_group import CampaignSegmentGroup  # noqa: PLC0415

        name = self.name

        definition: dict[str, Any]
        if isinstance(self.definition, CampaignSegmentGroup):
            definition = self.definition.to_dict()
        else:
            definition = self.definition.to_dict()

        description = self.description

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "definition": definition,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_segment_condition import CampaignSegmentCondition  # noqa: PLC0415
        from ..models.campaign_segment_group import CampaignSegmentGroup  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        def _parse_definition(data: object) -> CampaignSegmentCondition | CampaignSegmentGroup:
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

        definition = _parse_definition(d.pop("definition"))

        description = d.pop("description", UNSET)

        campaign_segment_write = cls(
            name=name,
            definition=definition,
            description=description,
        )

        return campaign_segment_write
