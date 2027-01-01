from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast

if TYPE_CHECKING:
  from ..models.closed_pull_request import ClosedPullRequest





T = TypeVar("T", bound="ClosedPullRequests")



@_attrs_define
class ClosedPullRequests:
    """ 
        Attributes:
            window_days (int): How many days back closed pull requests are kept.
            filling (bool): True while a forge's first read of the window has not finished, so
                `items` may be missing pull requests that closed inside it.
            items (list[ClosedPullRequest]): Newest close first.
     """

    window_days: int
    filling: bool
    items: list[ClosedPullRequest]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.closed_pull_request import ClosedPullRequest # noqa: PLC0415
        window_days = self.window_days

        filling = self.filling

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "windowDays": window_days,
            "filling": filling,
            "items": items,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.closed_pull_request import ClosedPullRequest # noqa: PLC0415
        d = dict(src_dict)
        window_days = d.pop("windowDays")

        filling = d.pop("filling")

        items = []
        _items = d.pop("items")
        for items_item_data in (_items):
            items_item = ClosedPullRequest.from_dict(items_item_data)



            items.append(items_item)


        closed_pull_requests = cls(
            window_days=window_days,
            filling=filling,
            items=items,
        )


        closed_pull_requests.additional_properties = d
        return closed_pull_requests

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
