from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_view_definition import AgencyBoardViewDefinition


T = TypeVar("T", bound="AgencyBoardViewCreate")


@_attrs_define
class AgencyBoardViewCreate:
    """
    Attributes:
        name (str):
        definition (AgencyBoardViewDefinition | Unset): The filters, grouping and search that make up one cut of a
            board. ⛔ Unknown keys are DROPPED on save rather than refused, so a newer console's extra control does not 400
            against an older engine mid-deploy — and dropping is safe because no value here is ever executed.
        is_default (bool | Unset):
    """

    name: str
    definition: AgencyBoardViewDefinition | Unset = UNSET
    is_default: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        definition: dict[str, Any] | Unset = UNSET
        if not isinstance(self.definition, Unset):
            definition = self.definition.to_dict()

        is_default = self.is_default

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
            }
        )
        if definition is not UNSET:
            field_dict["definition"] = definition
        if is_default is not UNSET:
            field_dict["is_default"] = is_default

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_view_definition import AgencyBoardViewDefinition  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        _definition = d.pop("definition", UNSET)
        definition: AgencyBoardViewDefinition | Unset
        if isinstance(_definition, Unset):
            definition = UNSET
        else:
            definition = AgencyBoardViewDefinition.from_dict(_definition)

        is_default = d.pop("is_default", UNSET)

        agency_board_view_create = cls(
            name=name,
            definition=definition,
            is_default=is_default,
        )

        agency_board_view_create.additional_properties = d
        return agency_board_view_create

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
