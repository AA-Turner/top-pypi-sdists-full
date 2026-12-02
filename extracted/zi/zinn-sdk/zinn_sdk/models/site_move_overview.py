from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.partner_hosting_slot import PartnerHostingSlot
    from ..models.partner_site_move import PartnerSiteMove


T = TypeVar("T", bound="SiteMoveOverview")


@_attrs_define
class SiteMoveOverview:
    """
    Attributes:
        slots (list[PartnerHostingSlot]):
        moves (list[PartnerSiteMove]):
    """

    slots: list[PartnerHostingSlot]
    moves: list[PartnerSiteMove]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slots = []
        for slots_item_data in self.slots:
            slots_item = slots_item_data.to_dict()
            slots.append(slots_item)

        moves = []
        for moves_item_data in self.moves:
            moves_item = moves_item_data.to_dict()
            moves.append(moves_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slots": slots,
                "moves": moves,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_hosting_slot import PartnerHostingSlot  # noqa: PLC0415
        from ..models.partner_site_move import PartnerSiteMove  # noqa: PLC0415

        d = dict(src_dict)
        slots = []
        _slots = d.pop("slots")
        for slots_item_data in _slots:
            slots_item = PartnerHostingSlot.from_dict(slots_item_data)

            slots.append(slots_item)

        moves = []
        _moves = d.pop("moves")
        for moves_item_data in _moves:
            moves_item = PartnerSiteMove.from_dict(moves_item_data)

            moves.append(moves_item)

        site_move_overview = cls(
            slots=slots,
            moves=moves,
        )

        site_move_overview.additional_properties = d
        return site_move_overview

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
