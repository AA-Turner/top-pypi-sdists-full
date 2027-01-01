from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.webhook_fact_comparison import WebhookFactComparison





T = TypeVar("T", bound="WebhookFactStats")



@_attrs_define
class WebhookFactStats:
    """ 
        Attributes:
            since (datetime.datetime): When the oldest count reported began, or when the server started if there is none.
            comparisons (list[WebhookFactComparison]): One row per forge and kind that has been compared, ordered by forge
                and kind.
     """

    since: datetime.datetime
    comparisons: list[WebhookFactComparison]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.webhook_fact_comparison import WebhookFactComparison # noqa: PLC0415
        since = self.since.isoformat()

        comparisons = []
        for comparisons_item_data in self.comparisons:
            comparisons_item = comparisons_item_data.to_dict()
            comparisons.append(comparisons_item)




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "since": since,
            "comparisons": comparisons,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.webhook_fact_comparison import WebhookFactComparison # noqa: PLC0415
        d = dict(src_dict)
        since = datetime.datetime.fromisoformat(d.pop("since"))




        comparisons = []
        _comparisons = d.pop("comparisons")
        for comparisons_item_data in (_comparisons):
            comparisons_item = WebhookFactComparison.from_dict(comparisons_item_data)



            comparisons.append(comparisons_item)


        webhook_fact_stats = cls(
            since=since,
            comparisons=comparisons,
        )


        webhook_fact_stats.additional_properties = d
        return webhook_fact_stats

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
