from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_conversation_context import MarketplaceConversationContext
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceConversation")


@_attrs_define
class MarketplaceConversation:
    """
    Attributes:
        id (UUID):
        context (MarketplaceConversationContext): Three contexts, one system. The context decides how hard the contact
            policy leans: hardest on `presales`, where nothing is paid and there is nothing to lose by leaving.
        is_buyer (bool):
        unread (int):
        blocked_by_me (bool): Whether your own organization blocks the other side. The reverse is never told.
        subject (str | Unset):
        sale_id (None | Unset | UUID):
        listing_id (None | Unset | UUID):
        counterparty_name (None | str | Unset): The seller's public name, shown to the BUYER only. Always null for the
            seller: no surface exposes a buyer's name to a seller.
        last_message_preview (None | str | Unset): The last readable message, whitespace collapsed, at most 120
            characters (an ellipsis marks a cut). A message held for review is never the preview, for either party. Null
            when the thread has no readable message.
        last_message_at (datetime.datetime | None | Unset):
    """

    id: UUID
    context: MarketplaceConversationContext
    is_buyer: bool
    unread: int
    blocked_by_me: bool
    subject: str | Unset = UNSET
    sale_id: None | Unset | UUID = UNSET
    listing_id: None | Unset | UUID = UNSET
    counterparty_name: None | str | Unset = UNSET
    last_message_preview: None | str | Unset = UNSET
    last_message_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        context = self.context.value

        is_buyer = self.is_buyer

        unread = self.unread

        blocked_by_me = self.blocked_by_me

        subject = self.subject

        sale_id: None | str | Unset
        if isinstance(self.sale_id, Unset):
            sale_id = UNSET
        elif isinstance(self.sale_id, UUID):
            sale_id = str(self.sale_id)
        else:
            sale_id = self.sale_id

        listing_id: None | str | Unset
        if isinstance(self.listing_id, Unset):
            listing_id = UNSET
        elif isinstance(self.listing_id, UUID):
            listing_id = str(self.listing_id)
        else:
            listing_id = self.listing_id

        counterparty_name: None | str | Unset
        if isinstance(self.counterparty_name, Unset):
            counterparty_name = UNSET
        else:
            counterparty_name = self.counterparty_name

        last_message_preview: None | str | Unset
        if isinstance(self.last_message_preview, Unset):
            last_message_preview = UNSET
        else:
            last_message_preview = self.last_message_preview

        last_message_at: None | str | Unset
        if isinstance(self.last_message_at, Unset):
            last_message_at = UNSET
        elif isinstance(self.last_message_at, datetime.datetime):
            last_message_at = self.last_message_at.isoformat()
        else:
            last_message_at = self.last_message_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "context": context,
                "is_buyer": is_buyer,
                "unread": unread,
                "blocked_by_me": blocked_by_me,
            }
        )
        if subject is not UNSET:
            field_dict["subject"] = subject
        if sale_id is not UNSET:
            field_dict["sale_id"] = sale_id
        if listing_id is not UNSET:
            field_dict["listing_id"] = listing_id
        if counterparty_name is not UNSET:
            field_dict["counterparty_name"] = counterparty_name
        if last_message_preview is not UNSET:
            field_dict["last_message_preview"] = last_message_preview
        if last_message_at is not UNSET:
            field_dict["last_message_at"] = last_message_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        context = MarketplaceConversationContext(d.pop("context"))

        is_buyer = d.pop("is_buyer")

        unread = d.pop("unread")

        blocked_by_me = d.pop("blocked_by_me")

        subject = d.pop("subject", UNSET)

        def _parse_sale_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sale_id_type_0 = UUID(data)

                return sale_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        sale_id = _parse_sale_id(d.pop("sale_id", UNSET))

        def _parse_listing_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                listing_id_type_0 = UUID(data)

                return listing_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        listing_id = _parse_listing_id(d.pop("listing_id", UNSET))

        def _parse_counterparty_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        counterparty_name = _parse_counterparty_name(d.pop("counterparty_name", UNSET))

        def _parse_last_message_preview(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        last_message_preview = _parse_last_message_preview(d.pop("last_message_preview", UNSET))

        def _parse_last_message_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_message_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_message_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_message_at = _parse_last_message_at(d.pop("last_message_at", UNSET))

        marketplace_conversation = cls(
            id=id,
            context=context,
            is_buyer=is_buyer,
            unread=unread,
            blocked_by_me=blocked_by_me,
            subject=subject,
            sale_id=sale_id,
            listing_id=listing_id,
            counterparty_name=counterparty_name,
            last_message_preview=last_message_preview,
            last_message_at=last_message_at,
        )

        marketplace_conversation.additional_properties = d
        return marketplace_conversation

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
