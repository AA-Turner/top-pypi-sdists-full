from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.campaign_segment_condition_operator import CampaignSegmentConditionOperator
from ..types import UNSET, Unset

T = TypeVar("T", bound="CampaignSegmentCondition")


@_attrs_define
class CampaignSegmentCondition:
    """
    Attributes:
        field (str): A key from `GET /v1/campaigns/segments/fields`. Anything else is refused.
        operator (CampaignSegmentConditionOperator):
        value (Any | Unset): A list of strings for `in`/`not_in`; a whole number for `gte`/`lte`; a two-element `[low,
            high]` for `between`; and for a `money` field an object `{currency, amount_minor}` — integer MINOR units and an
            ISO code, never a decimal.
    """

    field: str
    operator: CampaignSegmentConditionOperator
    value: Any | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        field = self.field

        operator = self.operator.value

        value = self.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "field": field,
                "operator": operator,
            }
        )
        if value is not UNSET:
            field_dict["value"] = value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        field = d.pop("field")

        operator = CampaignSegmentConditionOperator(d.pop("operator"))

        value = d.pop("value", UNSET)

        campaign_segment_condition = cls(
            field=field,
            operator=operator,
            value=value,
        )

        return campaign_segment_condition
