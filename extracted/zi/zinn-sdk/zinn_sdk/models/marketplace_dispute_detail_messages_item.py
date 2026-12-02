from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_dispute_detail_messages_item_from import MarketplaceDisputeDetailMessagesItemFrom
from ..models.user_text_class import UserTextClass
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.user_text_translation import UserTextTranslation


T = TypeVar("T", bound="MarketplaceDisputeDetailMessagesItem")


@_attrs_define
class MarketplaceDisputeDetailMessagesItem:
    """
    Attributes:
        id (UUID | Unset):
        body (str | Unset):
        from_ (MarketplaceDisputeDetailMessagesItemFrom | Unset):
        state (str | Unset):
        created_at (datetime.datetime | Unset):
        text_class (UserTextClass | Unset): docs/1067, ADR 0039. `verbatim`: published or identifying text (anchor
            texts, URLs, keywords, brand names, domains), never translated anywhere. `communication`: text for a person to
            read, translated per reader with the original shown. `structured`: numbers, choices, dates and money, never
            translated.
        lang (str | Unset): Language the message was written in.
        translation (None | Unset | UserTextTranslation): The ORIGINAL body in `staff_locale`, or `null`.
    """

    id: UUID | Unset = UNSET
    body: str | Unset = UNSET
    from_: MarketplaceDisputeDetailMessagesItemFrom | Unset = UNSET
    state: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    text_class: UserTextClass | Unset = UNSET
    lang: str | Unset = UNSET
    translation: None | Unset | UserTextTranslation = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.user_text_translation import UserTextTranslation  # noqa: PLC0415

        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        body = self.body

        from_: str | Unset = UNSET
        if not isinstance(self.from_, Unset):
            from_ = self.from_.value

        state = self.state

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        text_class: str | Unset = UNSET
        if not isinstance(self.text_class, Unset):
            text_class = self.text_class.value

        lang = self.lang

        translation: dict[str, Any] | None | Unset
        if isinstance(self.translation, Unset):
            translation = UNSET
        elif isinstance(self.translation, UserTextTranslation):
            translation = self.translation.to_dict()
        else:
            translation = self.translation

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if body is not UNSET:
            field_dict["body"] = body
        if from_ is not UNSET:
            field_dict["from"] = from_
        if state is not UNSET:
            field_dict["state"] = state
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if text_class is not UNSET:
            field_dict["text_class"] = text_class
        if lang is not UNSET:
            field_dict["lang"] = lang
        if translation is not UNSET:
            field_dict["translation"] = translation

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.user_text_translation import UserTextTranslation  # noqa: PLC0415

        d = dict(src_dict)
        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        body = d.pop("body", UNSET)

        _from_ = d.pop("from", UNSET)
        from_: MarketplaceDisputeDetailMessagesItemFrom | Unset
        if isinstance(_from_, Unset):
            from_ = UNSET
        else:
            from_ = MarketplaceDisputeDetailMessagesItemFrom(_from_)

        state = d.pop("state", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _text_class = d.pop("text_class", UNSET)
        text_class: UserTextClass | Unset
        if isinstance(_text_class, Unset):
            text_class = UNSET
        else:
            text_class = UserTextClass(_text_class)

        lang = d.pop("lang", UNSET)

        def _parse_translation(data: object) -> None | Unset | UserTextTranslation:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                translation_type_0 = UserTextTranslation.from_dict(data)

                return translation_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UserTextTranslation, data)

        translation = _parse_translation(d.pop("translation", UNSET))

        marketplace_dispute_detail_messages_item = cls(
            id=id,
            body=body,
            from_=from_,
            state=state,
            created_at=created_at,
            text_class=text_class,
            lang=lang,
            translation=translation,
        )

        marketplace_dispute_detail_messages_item.additional_properties = d
        return marketplace_dispute_detail_messages_item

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
