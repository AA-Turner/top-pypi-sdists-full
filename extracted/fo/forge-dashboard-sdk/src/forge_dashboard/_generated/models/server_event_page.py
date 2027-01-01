from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.server_event import ServerEvent





T = TypeVar("T", bound="ServerEventPage")



@_attrs_define
class ServerEventPage:
    """ 
        Attributes:
            events (list[ServerEvent]): Oldest first.
            cut (bool):
            earliest (datetime.datetime | Unset):
            next_before (str | Unset): Absent on the last page.
     """

    events: list[ServerEvent]
    cut: bool
    earliest: datetime.datetime | Unset = UNSET
    next_before: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.server_event import ServerEvent # noqa: PLC0415
        events = []
        for events_item_data in self.events:
            events_item = events_item_data.to_dict()
            events.append(events_item)



        cut = self.cut

        earliest: str | Unset = UNSET
        if not isinstance(self.earliest, Unset):
            earliest = self.earliest.isoformat()

        next_before = self.next_before


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "events": events,
            "cut": cut,
        })
        if earliest is not UNSET:
            field_dict["earliest"] = earliest
        if next_before is not UNSET:
            field_dict["nextBefore"] = next_before

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.server_event import ServerEvent # noqa: PLC0415
        d = dict(src_dict)
        events = []
        _events = d.pop("events")
        for events_item_data in (_events):
            events_item = ServerEvent.from_dict(events_item_data)



            events.append(events_item)


        cut = d.pop("cut")

        _earliest = d.pop("earliest", UNSET)
        earliest: datetime.datetime | Unset
        if isinstance(_earliest,  Unset):
            earliest = UNSET
        else:
            earliest = datetime.datetime.fromisoformat(_earliest)




        next_before = d.pop("nextBefore", UNSET)

        server_event_page = cls(
            events=events,
            cut=cut,
            earliest=earliest,
            next_before=next_before,
        )


        server_event_page.additional_properties = d
        return server_event_page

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
