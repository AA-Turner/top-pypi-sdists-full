from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.forge import Forge
from ..models.forge_notification_kind import ForgeNotificationKind
from ..models.forge_notification_kinds_item import ForgeNotificationKindsItem
from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="ForgeNotification")



@_attrs_define
class ForgeNotification:
    """ 
        Attributes:
            forge (Forge):
            full_name (str): The repository, as owner/name.
            number (int):
            title (str):
            url (str): The issue or pull request on the forge.
            kind (ForgeNotificationKind): What is true of the item: the account was mentioned in it, is
                assigned to it, or has its review requested. Where more than one
                holds, the newest wins.
            kinds (list[ForgeNotificationKindsItem]): Every reason that holds, in the order review request, assigned,
                mention. It includes `kind`.
            is_pull_request (bool):
            at (datetime.datetime): When the mention, assignment or request happened, or the
                notification's last update where the forge shows no event for it.
            hide_id (str | Unset): Names what put the item here to POST /api/v1/needs-you/hide and
                /unhide, as kind `notification`. A later mention has another one.
                Send it back as it is, and don't read anything into it.
            hidden (bool | Unset): True while this item is hidden. Absent otherwise.
            hidden_until (datetime.datetime | Unset): When the hide ends by itself. Absent when it has none.
     """

    forge: Forge
    full_name: str
    number: int
    title: str
    url: str
    kind: ForgeNotificationKind
    kinds: list[ForgeNotificationKindsItem]
    is_pull_request: bool
    at: datetime.datetime
    hide_id: str | Unset = UNSET
    hidden: bool | Unset = UNSET
    hidden_until: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        forge = self.forge.value

        full_name = self.full_name

        number = self.number

        title = self.title

        url = self.url

        kind = self.kind.value

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.value
            kinds.append(kinds_item)



        is_pull_request = self.is_pull_request

        at = self.at.isoformat()

        hide_id = self.hide_id

        hidden = self.hidden

        hidden_until: str | Unset = UNSET
        if not isinstance(self.hidden_until, Unset):
            hidden_until = self.hidden_until.isoformat()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "forge": forge,
            "fullName": full_name,
            "number": number,
            "title": title,
            "url": url,
            "kind": kind,
            "kinds": kinds,
            "isPullRequest": is_pull_request,
            "at": at,
        })
        if hide_id is not UNSET:
            field_dict["hideId"] = hide_id
        if hidden is not UNSET:
            field_dict["hidden"] = hidden
        if hidden_until is not UNSET:
            field_dict["hiddenUntil"] = hidden_until

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        forge = Forge(d.pop("forge"))




        full_name = d.pop("fullName")

        number = d.pop("number")

        title = d.pop("title")

        url = d.pop("url")

        kind = ForgeNotificationKind(d.pop("kind"))




        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in (_kinds):
            kinds_item = ForgeNotificationKindsItem(kinds_item_data)



            kinds.append(kinds_item)


        is_pull_request = d.pop("isPullRequest")

        at = datetime.datetime.fromisoformat(d.pop("at"))




        hide_id = d.pop("hideId", UNSET)

        hidden = d.pop("hidden", UNSET)

        _hidden_until = d.pop("hiddenUntil", UNSET)
        hidden_until: datetime.datetime | Unset
        if isinstance(_hidden_until,  Unset):
            hidden_until = UNSET
        else:
            hidden_until = datetime.datetime.fromisoformat(_hidden_until)




        forge_notification = cls(
            forge=forge,
            full_name=full_name,
            number=number,
            title=title,
            url=url,
            kind=kind,
            kinds=kinds,
            is_pull_request=is_pull_request,
            at=at,
            hide_id=hide_id,
            hidden=hidden,
            hidden_until=hidden_until,
        )


        forge_notification.additional_properties = d
        return forge_notification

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
