from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_visibility import AgencyBoardVisibility
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyBoardColumnUpdate")


@_attrs_define
class AgencyBoardColumnUpdate:
    """
    Attributes:
        name (str | Unset):
        visibility (AgencyBoardVisibility | Unset): Who may see this object. `internal` is always the default. A
            **card** reaches the client only when it is `client` **and its column is too** — an AND, not inheritance,
            because that is the only rule under which both of the obvious slips (dragging a shared card into an internal
            column; marking a column shared while it already holds internal cards) fail towards hiding.
        wip_limit (int | None | Unset):
        position (int | Unset):
        is_intake (bool | Unset):
    """

    name: str | Unset = UNSET
    visibility: AgencyBoardVisibility | Unset = UNSET
    wip_limit: int | None | Unset = UNSET
    position: int | Unset = UNSET
    is_intake: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        visibility: str | Unset = UNSET
        if not isinstance(self.visibility, Unset):
            visibility = self.visibility.value

        wip_limit: int | None | Unset
        if isinstance(self.wip_limit, Unset):
            wip_limit = UNSET
        else:
            wip_limit = self.wip_limit

        position = self.position

        is_intake = self.is_intake

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if visibility is not UNSET:
            field_dict["visibility"] = visibility
        if wip_limit is not UNSET:
            field_dict["wip_limit"] = wip_limit
        if position is not UNSET:
            field_dict["position"] = position
        if is_intake is not UNSET:
            field_dict["is_intake"] = is_intake

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        _visibility = d.pop("visibility", UNSET)
        visibility: AgencyBoardVisibility | Unset
        if isinstance(_visibility, Unset):
            visibility = UNSET
        else:
            visibility = AgencyBoardVisibility(_visibility)

        def _parse_wip_limit(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        wip_limit = _parse_wip_limit(d.pop("wip_limit", UNSET))

        position = d.pop("position", UNSET)

        is_intake = d.pop("is_intake", UNSET)

        agency_board_column_update = cls(
            name=name,
            visibility=visibility,
            wip_limit=wip_limit,
            position=position,
            is_intake=is_intake,
        )

        agency_board_column_update.additional_properties = d
        return agency_board_column_update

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
