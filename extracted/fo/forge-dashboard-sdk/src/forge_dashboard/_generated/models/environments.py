from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast

if TYPE_CHECKING:
  from ..models.environment import Environment





T = TypeVar("T", bound="Environments")



@_attrs_define
class Environments:
    """ The deployment environments of one repository. Torn-down ones are left out.

        Attributes:
            total (int): How many environments the deployments read name, which may be more
                than `items` holds. When `historyComplete` is false it is a floor.
            history_complete (bool): True when every deployment of the repository was read, so an item
                with no `live` has never had a success. False when only the newest
                50 were read.
            items (list[Environment]): Ordered by name. Holds every environment whose last finished
                deployment failed or whose attempt is waiting, then the most
                recently deployed up to ten.
     """

    total: int
    history_complete: bool
    items: list[Environment]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.environment import Environment # noqa: PLC0415
        total = self.total

        history_complete = self.history_complete

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "total": total,
            "historyComplete": history_complete,
            "items": items,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.environment import Environment # noqa: PLC0415
        d = dict(src_dict)
        total = d.pop("total")

        history_complete = d.pop("historyComplete")

        items = []
        _items = d.pop("items")
        for items_item_data in (_items):
            items_item = Environment.from_dict(items_item_data)



            items.append(items_item)


        environments = cls(
            total=total,
            history_complete=history_complete,
            items=items,
        )


        environments.additional_properties = d
        return environments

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
