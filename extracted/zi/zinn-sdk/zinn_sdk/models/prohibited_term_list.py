from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_choice import MarketplaceChoice
    from ..models.prohibited_allowance import ProhibitedAllowance
    from ..models.prohibited_term import ProhibitedTerm


T = TypeVar("T", bound="ProhibitedTermList")


@_attrs_define
class ProhibitedTermList:
    """
    Attributes:
        data (list[ProhibitedTerm]):
        allowances (list[ProhibitedAllowance]):
        match_types (list[MarketplaceChoice]):
        actions (list[MarketplaceChoice]):
    """

    data: list[ProhibitedTerm]
    allowances: list[ProhibitedAllowance]
    match_types: list[MarketplaceChoice]
    actions: list[MarketplaceChoice]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        allowances = []
        for allowances_item_data in self.allowances:
            allowances_item = allowances_item_data.to_dict()
            allowances.append(allowances_item)

        match_types = []
        for match_types_item_data in self.match_types:
            match_types_item = match_types_item_data.to_dict()
            match_types.append(match_types_item)

        actions = []
        for actions_item_data in self.actions:
            actions_item = actions_item_data.to_dict()
            actions.append(actions_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "allowances": allowances,
                "match_types": match_types,
                "actions": actions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_choice import MarketplaceChoice  # noqa: PLC0415
        from ..models.prohibited_allowance import ProhibitedAllowance  # noqa: PLC0415
        from ..models.prohibited_term import ProhibitedTerm  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ProhibitedTerm.from_dict(data_item_data)

            data.append(data_item)

        allowances = []
        _allowances = d.pop("allowances")
        for allowances_item_data in _allowances:
            allowances_item = ProhibitedAllowance.from_dict(allowances_item_data)

            allowances.append(allowances_item)

        match_types = []
        _match_types = d.pop("match_types")
        for match_types_item_data in _match_types:
            match_types_item = MarketplaceChoice.from_dict(match_types_item_data)

            match_types.append(match_types_item)

        actions = []
        _actions = d.pop("actions")
        for actions_item_data in _actions:
            actions_item = MarketplaceChoice.from_dict(actions_item_data)

            actions.append(actions_item)

        prohibited_term_list = cls(
            data=data,
            allowances=allowances,
            match_types=match_types,
            actions=actions,
        )

        prohibited_term_list.additional_properties = d
        return prohibited_term_list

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
