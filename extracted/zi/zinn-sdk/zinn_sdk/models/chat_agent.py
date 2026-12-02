from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.chat_agent_launcher_position import ChatAgentLauncherPosition
from ..models.chat_agent_status import ChatAgentStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.chat_agent_source import ChatAgentSource


T = TypeVar("T", bound="ChatAgent")


@_attrs_define
class ChatAgent:
    """One site's AI chat agent (W42-L, `docs/594`). Everything a visitor sees is the customer's own branding — this
    product is white-label by default.

        Attributes:
            id (UUID):
            name (str): What the agent calls itself to visitors. The customer's brand, not ours.
            status (ChatAgentStatus): `paused` stops it answering and keeps everything it has learned, so switching back on
                is instant rather than a re-index.
            public_key (str): Carried in the embed snippet. It identifies the agent and authorises nothing a page's reader
                could not already do — the fence is `allowed_origins`.
            allowed_origins (list[str]): Origins the public endpoints will answer for. ⛔ **Empty refuses everything** — it
                means "not installed yet", never "allow anything".
            sources (list[ChatAgentSource]):
            site_id (None | Unset | UUID):
            greeting (str | Unset):
            persona (str | Unset): Free text describing tone and what to say. ⛔ It cannot widen what the agent may read —
                retrieval decides that before the model sees anything.
            brand_colour (str | Unset):  Example: #2563eb.
            launcher_position (ChatAgentLauncherPosition | Unset):
            handoff_enabled (bool | Unset): Offer to pass the visitor to a person when the agent cannot answer.
            monthly_message_cap (int | Unset): Messages included per calendar month. Checked before each answer.
            messages_this_month (int | Unset):
            indexed_chunks (int | Unset): Passages of the site currently searchable. Zero means it knows nothing yet.
            embed_snippet (str | Unset): The two lines to paste into any website.
    """

    id: UUID
    name: str
    status: ChatAgentStatus
    public_key: str
    allowed_origins: list[str]
    sources: list[ChatAgentSource]
    site_id: None | Unset | UUID = UNSET
    greeting: str | Unset = UNSET
    persona: str | Unset = UNSET
    brand_colour: str | Unset = UNSET
    launcher_position: ChatAgentLauncherPosition | Unset = UNSET
    handoff_enabled: bool | Unset = UNSET
    monthly_message_cap: int | Unset = UNSET
    messages_this_month: int | Unset = UNSET
    indexed_chunks: int | Unset = UNSET
    embed_snippet: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        status = self.status.value

        public_key = self.public_key

        allowed_origins = self.allowed_origins

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.to_dict()
            sources.append(sources_item)

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        greeting = self.greeting

        persona = self.persona

        brand_colour = self.brand_colour

        launcher_position: str | Unset = UNSET
        if not isinstance(self.launcher_position, Unset):
            launcher_position = self.launcher_position.value

        handoff_enabled = self.handoff_enabled

        monthly_message_cap = self.monthly_message_cap

        messages_this_month = self.messages_this_month

        indexed_chunks = self.indexed_chunks

        embed_snippet = self.embed_snippet

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "status": status,
                "public_key": public_key,
                "allowed_origins": allowed_origins,
                "sources": sources,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if greeting is not UNSET:
            field_dict["greeting"] = greeting
        if persona is not UNSET:
            field_dict["persona"] = persona
        if brand_colour is not UNSET:
            field_dict["brand_colour"] = brand_colour
        if launcher_position is not UNSET:
            field_dict["launcher_position"] = launcher_position
        if handoff_enabled is not UNSET:
            field_dict["handoff_enabled"] = handoff_enabled
        if monthly_message_cap is not UNSET:
            field_dict["monthly_message_cap"] = monthly_message_cap
        if messages_this_month is not UNSET:
            field_dict["messages_this_month"] = messages_this_month
        if indexed_chunks is not UNSET:
            field_dict["indexed_chunks"] = indexed_chunks
        if embed_snippet is not UNSET:
            field_dict["embed_snippet"] = embed_snippet

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.chat_agent_source import ChatAgentSource  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        status = ChatAgentStatus(d.pop("status"))

        public_key = d.pop("public_key")

        allowed_origins = cast(list[str], d.pop("allowed_origins"))

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = ChatAgentSource.from_dict(sources_item_data)

            sources.append(sources_item)

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        greeting = d.pop("greeting", UNSET)

        persona = d.pop("persona", UNSET)

        brand_colour = d.pop("brand_colour", UNSET)

        _launcher_position = d.pop("launcher_position", UNSET)
        launcher_position: ChatAgentLauncherPosition | Unset
        if isinstance(_launcher_position, Unset):
            launcher_position = UNSET
        else:
            launcher_position = ChatAgentLauncherPosition(_launcher_position)

        handoff_enabled = d.pop("handoff_enabled", UNSET)

        monthly_message_cap = d.pop("monthly_message_cap", UNSET)

        messages_this_month = d.pop("messages_this_month", UNSET)

        indexed_chunks = d.pop("indexed_chunks", UNSET)

        embed_snippet = d.pop("embed_snippet", UNSET)

        chat_agent = cls(
            id=id,
            name=name,
            status=status,
            public_key=public_key,
            allowed_origins=allowed_origins,
            sources=sources,
            site_id=site_id,
            greeting=greeting,
            persona=persona,
            brand_colour=brand_colour,
            launcher_position=launcher_position,
            handoff_enabled=handoff_enabled,
            monthly_message_cap=monthly_message_cap,
            messages_this_month=messages_this_month,
            indexed_chunks=indexed_chunks,
            embed_snippet=embed_snippet,
        )

        chat_agent.additional_properties = d
        return chat_agent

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
