from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ticket_author_kind import TicketAuthorKind
from ..models.ticket_message_translation_state import TicketMessageTranslationState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ticket_attachment import TicketAttachment
    from ..models.user_text_translation import UserTextTranslation


T = TypeVar("T", bound="TicketMessage")


@_attrs_define
class TicketMessage:
    """One entry in a ticket thread. `internal` messages are staff-only notes and are never returned on the customer
    surface — the customer query does not fetch them. There is deliberately **no author id**: the console renders
    `author_name`, and a customer must never receive a staff user id or email address. On the customer surface a staff
    author is shown by first name only.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            ticket_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            author_type (TicketAuthorKind): Who wrote a message — the customer, the support team or the platform.
            author_name (str): Display name of the author. `system` messages are attributed to the brand.
            body (str):
            internal (bool): A staff-only note. Always false on the customer surface — such messages are excluded from the
                customer thread entirely rather than flagged.
            via_email (bool): This message arrived as an email reply rather than being typed into a console. Shown on
                **both** surfaces: staff need it to explain a message with no author name, and the customer needs it because a
                reply sent from their phone appearing in their thread with no indication of how it got there reads as an
                impersonation.
            sender_verified (bool): For an emailed reply, whether the sending address belongs to a user of this org. `false`
                still shows the message — it is attached and flagged rather than dropped, so a customer replying from a personal
                address is never silently ignored — and the surface must say so. ⛔ It describes a **forgeable** envelope sender,
                so it is a badge and never a permission. Always `true` for a message typed into a console.
            lang (str): The BCP-47 language this message was actually **written** in, detected from the text. ⛔ Not the
                author's account locale — the two disagree constantly, and the difference is the point: a customer whose account
                says `en` because nobody changed the default routinely writes in their own language. Empty means "not detected",
                never "English".
            translation_state (TicketMessageTranslationState): How `body` came to be what it is. ⛔ Three values rather than
                a boolean: `failed` and `not_needed` both mean "no translation exists" and mean **opposite** things to the
                reader, and a boolean collapses them into the reassuring one. On `failed`, `body` is the author's ORIGINAL text
                and the surface must say the translation did not happen.
            body_original (str): The author's own words, when `body` is a machine translation. Empty when `body` IS the
                original.

                ⛔ Returned on **both** surfaces. A translated-only view means nobody can check whether the translation is wrong,
                which is how a support answer ends up addressing a question the customer did not ask.
            attachments (list[TicketAttachment]): Files on this message.
            created_at (datetime.datetime):
            staff_translation (None | Unset | UserTextTranslation): Admin surface only: the author's own words translated
                into the reading staff member's language, or `null` when they already read it (same language, or English staff
                on a message whose `body` is the English translation). Never on the customer surface. Stored text is never
                rewritten.
            ai_authored (bool | Unset): The words are an AI's: the support agent, the triage draft or auto-send, the advice
                reply, the fixed notice, or a reseller's AI (P1-172). **Staff surface only**: absent on the customer surface.
                `author_type` stays `staff`/`system`, so an AI reply still counts as our answer everywhere that asks. False on
                messages written before 2026-12-02 (the flag was not recorded then).
    """

    id: UUID
    ticket_id: UUID
    author_type: TicketAuthorKind
    author_name: str
    body: str
    internal: bool
    via_email: bool
    sender_verified: bool
    lang: str
    translation_state: TicketMessageTranslationState
    body_original: str
    attachments: list[TicketAttachment]
    created_at: datetime.datetime
    staff_translation: None | Unset | UserTextTranslation = UNSET
    ai_authored: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.user_text_translation import UserTextTranslation  # noqa: PLC0415

        id = str(self.id)

        ticket_id = str(self.ticket_id)

        author_type = self.author_type.value

        author_name = self.author_name

        body = self.body

        internal = self.internal

        via_email = self.via_email

        sender_verified = self.sender_verified

        lang = self.lang

        translation_state = self.translation_state.value

        body_original = self.body_original

        attachments = []
        for attachments_item_data in self.attachments:
            attachments_item = attachments_item_data.to_dict()
            attachments.append(attachments_item)

        created_at = self.created_at.isoformat()

        staff_translation: dict[str, Any] | None | Unset
        if isinstance(self.staff_translation, Unset):
            staff_translation = UNSET
        elif isinstance(self.staff_translation, UserTextTranslation):
            staff_translation = self.staff_translation.to_dict()
        else:
            staff_translation = self.staff_translation

        ai_authored = self.ai_authored

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "ticket_id": ticket_id,
                "author_type": author_type,
                "author_name": author_name,
                "body": body,
                "internal": internal,
                "via_email": via_email,
                "sender_verified": sender_verified,
                "lang": lang,
                "translation_state": translation_state,
                "body_original": body_original,
                "attachments": attachments,
                "created_at": created_at,
            }
        )
        if staff_translation is not UNSET:
            field_dict["staff_translation"] = staff_translation
        if ai_authored is not UNSET:
            field_dict["ai_authored"] = ai_authored

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ticket_attachment import TicketAttachment  # noqa: PLC0415
        from ..models.user_text_translation import UserTextTranslation  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        ticket_id = UUID(d.pop("ticket_id"))

        author_type = TicketAuthorKind(d.pop("author_type"))

        author_name = d.pop("author_name")

        body = d.pop("body")

        internal = d.pop("internal")

        via_email = d.pop("via_email")

        sender_verified = d.pop("sender_verified")

        lang = d.pop("lang")

        translation_state = TicketMessageTranslationState(d.pop("translation_state"))

        body_original = d.pop("body_original")

        attachments = []
        _attachments = d.pop("attachments")
        for attachments_item_data in _attachments:
            attachments_item = TicketAttachment.from_dict(attachments_item_data)

            attachments.append(attachments_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_staff_translation(data: object) -> None | Unset | UserTextTranslation:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                staff_translation_type_0 = UserTextTranslation.from_dict(data)

                return staff_translation_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UserTextTranslation, data)

        staff_translation = _parse_staff_translation(d.pop("staff_translation", UNSET))

        ai_authored = d.pop("ai_authored", UNSET)

        ticket_message = cls(
            id=id,
            ticket_id=ticket_id,
            author_type=author_type,
            author_name=author_name,
            body=body,
            internal=internal,
            via_email=via_email,
            sender_verified=sender_verified,
            lang=lang,
            translation_state=translation_state,
            body_original=body_original,
            attachments=attachments,
            created_at=created_at,
            staff_translation=staff_translation,
            ai_authored=ai_authored,
        )

        ticket_message.additional_properties = d
        return ticket_message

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
