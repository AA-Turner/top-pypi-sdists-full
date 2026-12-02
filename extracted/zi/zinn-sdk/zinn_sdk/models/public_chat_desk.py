from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.public_chat_desk_links_item import PublicChatDeskLinksItem


T = TypeVar("T", bound="PublicChatDesk")


@_attrs_define
class PublicChatDesk:
    """Present only on OUR OWN chat (zinndigital.com and the product sites): the extra routes the launcher offers — a
    ticket form and links — and the Turnstile site key the ticket form must solve (`null` when Turnstile is not
    configured).

        Attributes:
            ticket (bool):
            avatar_url (str): Zinn®, our Viking, as the chat's avatar (a square SVG, head and shoulders). Only our own chat
                carries it, because only our own chat carries `desk`: a customer's chat is their brand and never shows him.
            avatar_name (str): The avatar's name, `Zinn®` (a brand name, the same in every language).
            turnstile_site_key (None | str):
            person (bool): Whether the launcher offers "Talk to a person" now — the office-hours setting
                (`getAdminLiveChatHours`, default Off all day). False hides the option.
            links (list[PublicChatDeskLinksItem]):
            turnstile_frame (None | str | Unset): The challenge page to frame for THIS page (`getPublicChatChallenge`),
                preferred over rendering `turnstile_site_key` directly so the ticket form works on every site the chat is
                allowed on (Q272). `null` when no site key is configured.
    """

    ticket: bool
    avatar_url: str
    avatar_name: str
    turnstile_site_key: None | str
    person: bool
    links: list[PublicChatDeskLinksItem]
    turnstile_frame: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ticket = self.ticket

        avatar_url = self.avatar_url

        avatar_name = self.avatar_name

        turnstile_site_key: None | str
        turnstile_site_key = self.turnstile_site_key

        person = self.person

        links = []
        for links_item_data in self.links:
            links_item = links_item_data.to_dict()
            links.append(links_item)

        turnstile_frame: None | str | Unset
        if isinstance(self.turnstile_frame, Unset):
            turnstile_frame = UNSET
        else:
            turnstile_frame = self.turnstile_frame

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ticket": ticket,
                "avatar_url": avatar_url,
                "avatar_name": avatar_name,
                "turnstile_site_key": turnstile_site_key,
                "person": person,
                "links": links,
            }
        )
        if turnstile_frame is not UNSET:
            field_dict["turnstile_frame"] = turnstile_frame

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_chat_desk_links_item import PublicChatDeskLinksItem  # noqa: PLC0415

        d = dict(src_dict)
        ticket = d.pop("ticket")

        avatar_url = d.pop("avatar_url")

        avatar_name = d.pop("avatar_name")

        def _parse_turnstile_site_key(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        turnstile_site_key = _parse_turnstile_site_key(d.pop("turnstile_site_key"))

        person = d.pop("person")

        links = []
        _links = d.pop("links")
        for links_item_data in _links:
            links_item = PublicChatDeskLinksItem.from_dict(links_item_data)

            links.append(links_item)

        def _parse_turnstile_frame(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        turnstile_frame = _parse_turnstile_frame(d.pop("turnstile_frame", UNSET))

        public_chat_desk = cls(
            ticket=ticket,
            avatar_url=avatar_url,
            avatar_name=avatar_name,
            turnstile_site_key=turnstile_site_key,
            person=person,
            links=links,
            turnstile_frame=turnstile_frame,
        )

        public_chat_desk.additional_properties = d
        return public_chat_desk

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
