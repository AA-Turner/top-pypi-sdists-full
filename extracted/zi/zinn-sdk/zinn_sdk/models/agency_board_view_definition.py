from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_view_definition_filter import AgencyBoardViewDefinitionFilter
from ..models.agency_board_view_definition_group_by import AgencyBoardViewDefinitionGroupBy
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyBoardViewDefinition")


@_attrs_define
class AgencyBoardViewDefinition:
    """The filters, grouping and search that make up one cut of a board. ⛔ Unknown keys are DROPPED on save rather than
    refused, so a newer console's extra control does not 400 against an older engine mid-deploy — and dropping is safe
    because no value here is ever executed.

        Attributes:
            search (str | Unset):
            filter_ (AgencyBoardViewDefinitionFilter | Unset):
            label_id (str | Unset):
            group_by (AgencyBoardViewDefinitionGroupBy | Unset):
            show_archived (bool | Unset):
    """

    search: str | Unset = UNSET
    filter_: AgencyBoardViewDefinitionFilter | Unset = UNSET
    label_id: str | Unset = UNSET
    group_by: AgencyBoardViewDefinitionGroupBy | Unset = UNSET
    show_archived: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        search = self.search

        filter_: str | Unset = UNSET
        if not isinstance(self.filter_, Unset):
            filter_ = self.filter_.value

        label_id = self.label_id

        group_by: str | Unset = UNSET
        if not isinstance(self.group_by, Unset):
            group_by = self.group_by.value

        show_archived = self.show_archived

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if search is not UNSET:
            field_dict["search"] = search
        if filter_ is not UNSET:
            field_dict["filter"] = filter_
        if label_id is not UNSET:
            field_dict["labelId"] = label_id
        if group_by is not UNSET:
            field_dict["groupBy"] = group_by
        if show_archived is not UNSET:
            field_dict["showArchived"] = show_archived

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        search = d.pop("search", UNSET)

        _filter_ = d.pop("filter", UNSET)
        filter_: AgencyBoardViewDefinitionFilter | Unset
        if isinstance(_filter_, Unset):
            filter_ = UNSET
        else:
            filter_ = AgencyBoardViewDefinitionFilter(_filter_)

        label_id = d.pop("labelId", UNSET)

        _group_by = d.pop("groupBy", UNSET)
        group_by: AgencyBoardViewDefinitionGroupBy | Unset
        if isinstance(_group_by, Unset):
            group_by = UNSET
        else:
            group_by = AgencyBoardViewDefinitionGroupBy(_group_by)

        show_archived = d.pop("showArchived", UNSET)

        agency_board_view_definition = cls(
            search=search,
            filter_=filter_,
            label_id=label_id,
            group_by=group_by,
            show_archived=show_archived,
        )

        agency_board_view_definition.additional_properties = d
        return agency_board_view_definition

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
