from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_visibility import AgencyBoardVisibility

T = TypeVar("T", bound="AgencyBoardAttachmentUpdate")


@_attrs_define
class AgencyBoardAttachmentUpdate:
    """
    Attributes:
        visibility (AgencyBoardVisibility): Who may see this object. `internal` is always the default. A **card**
            reaches the client only when it is `client` **and its column is too** — an AND, not inheritance, because that is
            the only rule under which both of the obvious slips (dragging a shared card into an internal column; marking a
            column shared while it already holds internal cards) fail towards hiding.
    """

    visibility: AgencyBoardVisibility
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        visibility = self.visibility.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "visibility": visibility,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        visibility = AgencyBoardVisibility(d.pop("visibility"))

        agency_board_attachment_update = cls(
            visibility=visibility,
        )

        agency_board_attachment_update.additional_properties = d
        return agency_board_attachment_update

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
