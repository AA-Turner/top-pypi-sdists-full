from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
  from ..models.deployment_history_entry import DeploymentHistoryEntry





T = TypeVar("T", bound="DeploymentHistory")



@_attrs_define
class DeploymentHistory:
    """ 
        Attributes:
            environment (str):
            more (bool): True when there are older deployments of the environment than the ones listed.
            items (list[DeploymentHistoryEntry]): Newest first.
            history_url (str | Unset): Every deployment of the environment, on the forge.
     """

    environment: str
    more: bool
    items: list[DeploymentHistoryEntry]
    history_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.deployment_history_entry import DeploymentHistoryEntry # noqa: PLC0415
        environment = self.environment

        more = self.more

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)



        history_url = self.history_url


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "environment": environment,
            "more": more,
            "items": items,
        })
        if history_url is not UNSET:
            field_dict["historyUrl"] = history_url

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.deployment_history_entry import DeploymentHistoryEntry # noqa: PLC0415
        d = dict(src_dict)
        environment = d.pop("environment")

        more = d.pop("more")

        items = []
        _items = d.pop("items")
        for items_item_data in (_items):
            items_item = DeploymentHistoryEntry.from_dict(items_item_data)



            items.append(items_item)


        history_url = d.pop("historyUrl", UNSET)

        deployment_history = cls(
            environment=environment,
            more=more,
            items=items,
            history_url=history_url,
        )


        deployment_history.additional_properties = d
        return deployment_history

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
