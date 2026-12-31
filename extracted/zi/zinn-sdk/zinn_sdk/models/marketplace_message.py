from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.user_text_translation import UserTextTranslation


T = TypeVar("T", bound="MarketplaceMessage")


@_attrs_define
class MarketplaceMessage:
    """
    Attributes:
        id (UUID):
        conversation_id (UUID): The thread the message belongs to. Report and block are asked of it, on an order's chat
            too.
        body (str): What the reader sees — the masked form where the policy masked it. The original is always kept in
            the order record and is what a dispute reads; it is not in this payload, because a masked message whose original
            is one call away is not masked.
        mine (bool):
        created_at (datetime.datetime):
        from_staff (bool | Unset):
        source_locale (str | Unset): BCP-47. Participants write in their own language; a message is translated FOR THE
            READER and the original is always shown, never replaced. Detected from the text when reader translation is on;
            the sender's declared locale otherwise.
        translation (None | Unset | UserTextTranslation): The message in the reader's language (`?locale=`, else the
            account locale); `body` stays the original, offered behind "show original". Null for your own messages, when no
            translation is needed, when reader translation is off, or when a translation would have altered the order's
            anchor texts or URLs.
        masked (bool | Unset):
        policy_notice (str | Unset): A message KEY, rendered in every locale by the client. Set only for the SENDER of a
            masked message — telling the recipient "they tried to give you an email address" would be an accusation we have
            no business making at this confidence.
        held (bool | Unset): Only on the send response. The one case where reporting "sent" would be a lie.
    """

    id: UUID
    conversation_id: UUID
    body: str
    mine: bool
    created_at: datetime.datetime
    from_staff: bool | Unset = UNSET
    source_locale: str | Unset = UNSET
    translation: None | Unset | UserTextTranslation = UNSET
    masked: bool | Unset = UNSET
    policy_notice: str | Unset = UNSET
    held: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.user_text_translation import UserTextTranslation  # noqa: PLC0415

        id = str(self.id)

        conversation_id = str(self.conversation_id)

        body = self.body

        mine = self.mine

        created_at = self.created_at.isoformat()

        from_staff = self.from_staff

        source_locale = self.source_locale

        translation: dict[str, Any] | None | Unset
        if isinstance(self.translation, Unset):
            translation = UNSET
        elif isinstance(self.translation, UserTextTranslation):
            translation = self.translation.to_dict()
        else:
            translation = self.translation

        masked = self.masked

        policy_notice = self.policy_notice

        held = self.held

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "conversation_id": conversation_id,
                "body": body,
                "mine": mine,
                "created_at": created_at,
            }
        )
        if from_staff is not UNSET:
            field_dict["from_staff"] = from_staff
        if source_locale is not UNSET:
            field_dict["source_locale"] = source_locale
        if translation is not UNSET:
            field_dict["translation"] = translation
        if masked is not UNSET:
            field_dict["masked"] = masked
        if policy_notice is not UNSET:
            field_dict["policy_notice"] = policy_notice
        if held is not UNSET:
            field_dict["held"] = held

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.user_text_translation import UserTextTranslation  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        conversation_id = UUID(d.pop("conversation_id"))

        body = d.pop("body")

        mine = d.pop("mine")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        from_staff = d.pop("from_staff", UNSET)

        source_locale = d.pop("source_locale", UNSET)

        def _parse_translation(data: object) -> None | Unset | UserTextTranslation:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                translation_type_1 = UserTextTranslation.from_dict(data)

                return translation_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UserTextTranslation, data)

        translation = _parse_translation(d.pop("translation", UNSET))

        masked = d.pop("masked", UNSET)

        policy_notice = d.pop("policy_notice", UNSET)

        held = d.pop("held", UNSET)

        marketplace_message = cls(
            id=id,
            conversation_id=conversation_id,
            body=body,
            mine=mine,
            created_at=created_at,
            from_staff=from_staff,
            source_locale=source_locale,
            translation=translation,
            masked=masked,
            policy_notice=policy_notice,
            held=held,
        )

        marketplace_message.additional_properties = d
        return marketplace_message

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
