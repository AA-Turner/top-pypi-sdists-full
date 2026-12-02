from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_form_entry_answers_item import SiteFormEntryAnswersItem


T = TypeVar("T", bound="SiteFormEntry")


@_attrs_define
class SiteFormEntry:
    """
    Attributes:
        id (UUID):
        form (str): The form's own name (`_form`).
        recipient (str): The site mailbox the entry was e-mailed to.
        reply_to (str): The visitor's address, as typed.
        name (str):
        locale (str):
        answers (list[SiteFormEntryAnswersItem]):
        emailed (bool): False when the e-mail to the mailbox could not be sent.
        created_at (datetime.datetime):
    """

    id: UUID
    form: str
    recipient: str
    reply_to: str
    name: str
    locale: str
    answers: list[SiteFormEntryAnswersItem]
    emailed: bool
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        form = self.form

        recipient = self.recipient

        reply_to = self.reply_to

        name = self.name

        locale = self.locale

        answers = []
        for answers_item_data in self.answers:
            answers_item = answers_item_data.to_dict()
            answers.append(answers_item)

        emailed = self.emailed

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "form": form,
                "recipient": recipient,
                "replyTo": reply_to,
                "name": name,
                "locale": locale,
                "answers": answers,
                "emailed": emailed,
                "createdAt": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_form_entry_answers_item import SiteFormEntryAnswersItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        form = d.pop("form")

        recipient = d.pop("recipient")

        reply_to = d.pop("replyTo")

        name = d.pop("name")

        locale = d.pop("locale")

        answers = []
        _answers = d.pop("answers")
        for answers_item_data in _answers:
            answers_item = SiteFormEntryAnswersItem.from_dict(answers_item_data)

            answers.append(answers_item)

        emailed = d.pop("emailed")

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        site_form_entry = cls(
            id=id,
            form=form,
            recipient=recipient,
            reply_to=reply_to,
            name=name,
            locale=locale,
            answers=answers,
            emailed=emailed,
            created_at=created_at,
        )

        site_form_entry.additional_properties = d
        return site_form_entry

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
