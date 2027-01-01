from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="InactiveSchedule")



@_attrs_define
class InactiveSchedule:
    """ A scheduled workflow GitHub turned off because its repository saw no
    activity for 60 days. It runs again once someone turns it on, on the
    forge. No notification is sent.

        Attributes:
            workflow (str): The workflow's file name, such as "nightly.yml".
            name (str): The workflow's name.
            url (str): The workflow's page on the forge, where it is turned on.
            hide_id (str): Names this line to POST /api/v1/needs-you/hide and /unhide, as kind
                `inactiveSchedule`. A hide without `days` holds until the workflow
                is turned on. Send it back as it is, and don't read anything into
                it.
            hidden (bool | Unset): True while this item is hidden. Absent otherwise.
            hidden_until (datetime.datetime | Unset): When the hide ends by itself. Absent when it has no end.
     """

    workflow: str
    name: str
    url: str
    hide_id: str
    hidden: bool | Unset = UNSET
    hidden_until: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        workflow = self.workflow

        name = self.name

        url = self.url

        hide_id = self.hide_id

        hidden = self.hidden

        hidden_until: str | Unset = UNSET
        if not isinstance(self.hidden_until, Unset):
            hidden_until = self.hidden_until.isoformat()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "workflow": workflow,
            "name": name,
            "url": url,
            "hideId": hide_id,
        })
        if hidden is not UNSET:
            field_dict["hidden"] = hidden
        if hidden_until is not UNSET:
            field_dict["hiddenUntil"] = hidden_until

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        workflow = d.pop("workflow")

        name = d.pop("name")

        url = d.pop("url")

        hide_id = d.pop("hideId")

        hidden = d.pop("hidden", UNSET)

        _hidden_until = d.pop("hiddenUntil", UNSET)
        hidden_until: datetime.datetime | Unset
        if isinstance(_hidden_until,  Unset):
            hidden_until = UNSET
        else:
            hidden_until = datetime.datetime.fromisoformat(_hidden_until)




        inactive_schedule = cls(
            workflow=workflow,
            name=name,
            url=url,
            hide_id=hide_id,
            hidden=hidden,
            hidden_until=hidden_until,
        )


        inactive_schedule.additional_properties = d
        return inactive_schedule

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
